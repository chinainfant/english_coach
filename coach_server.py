"""
Language Coach — backend (stdlib only; includes its own EvoMap client).

多语种（英/日/韩/西）口语陪练与纠错教练。每位用户 × 每个语种 = 一个独立 EvoMap node
（方案A：懒注册，真正开练才建）。提示词按语种完全独立，绝不串味。

  GET  /api/languages         -> 支持的语种
  GET  /api/models            -> 可选模型
  POST /api/start             -> 要求先自报身份
  POST /api/identify          -> 仅确认身份（小智小智，我是<名字>）-> 返回语种列表
  POST /api/select-language   -> 定语种 -> 懒注册 (user,lang) node -> 拉该语种最新画像 -> 建 system prompt
  POST /api/chat              -> 流式回复（该语种内联纠错）
  POST /api/end               -> ReAct 反思：合并出新画像 + 中文总结（JSON 校验失败重试<=3）
  POST /api/publish           -> 把新画像发布到 (user,lang) node
  POST /api/latest-experience -> 该 (user,lang) node 的最新经验
  POST /api/similar           -> 同语种社交匹配（兴趣70% + 同体系水平接近30%）

每步都记到 chat_log.jsonl。
"""
from __future__ import annotations

import os
import re
import sys
import json
import time
import hashlib
import datetime
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load_env(path):
    if not Path(path).exists():
        return
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env(HERE / ".env")
import evomap_client as E          # noqa: E402

E.configure_logging(False)

PORT = int(os.environ.get("COACH_PORT", "8095"))
BASE = os.environ.get("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1")
ALLOWED_MODELS = ["Qwen/Qwen3.6-27B", "deepseek-ai/DeepSeek-V4-Pro"]
PROFILE_TAG = "language-coach-profile"
LEGACY_ENGLISH_PROFILE_TAG = "english-coach-profile"
SCHEMA_VER = "1.6.0"
USER_NODES_PATH = HERE / "user_nodes.json"
_userlock = threading.Lock()

# ----------------------------------------------------------- 语种注册表
LANGS = {
    "english":  {"label": "英语",   "speak": "English", "scale": "CEFR"},
    "japanese": {"label": "日语",   "speak": "日本語",  "scale": "JLPT"},
    "korean":   {"label": "韩语",   "speak": "한국어",  "scale": "TOPIK"},
    "spanish":  {"label": "西班牙语", "speak": "Español", "scale": "CEFR"},
}
DEFAULT_LANG = "english"


def lang_ok(lang):
    return lang if lang in LANGS else DEFAULT_LANG


def require_lang(value):
    """API 边界严格校验，避免漏传/拼错语种时悄悄落入英语 node。"""
    lang = str(value or "").strip().lower()
    return lang if lang in LANGS else None


_LEVELS = {
    "CEFR":  {"a1": 1, "a2": 2, "b1": 3, "b2": 4, "c1": 5, "c2": 6},
    "JLPT":  {"n5": 1, "n4": 2, "n3": 3, "n2": 4, "n1": 5},
    "TOPIK": {"1급": 1, "2급": 2, "3급": 3, "4급": 4, "5급": 5, "6급": 6,
              "topik1": 1, "topik2": 2, "topik3": 3, "topik4": 4, "topik5": 5, "topik6": 6},
}

DEFAULT_PROFILE = {
    "version": 0,
    "level": "unknown (first session — assess gently)",
    "weak_grammar": [],
    "target_words": [],
    "error_log": [],
    "focus": "First session: chat about everyday topics and observe the learner's level.",
    "interests": [],   # 兴趣/话题标签（用于下次对话 + 同语种社交匹配；不显示在前端反思卡）
    "about": "",       # 基础信息 + 聊天关键信息
}


def pick_model(name):
    return name if name in ALLOWED_MODELS else ALLOWED_MODELS[0]


# ------------------------------------------------------------ user × lang 身份
def _user_key(name):
    return re.sub(r"\s+", "", str(name or "")).casefold()


def parse_identity(message):
    """Require the explicit wake phrase: 小智小智，我是<name>."""
    match = re.fullmatch(
        r"\s*小智\s*小智[\s，,：:]*我是\s*([^\s，。！？,.!?]{1,20})\s*[。！？.!]?\s*",
        str(message or ""), re.IGNORECASE)
    return match.group(1).strip() if match else None


def _load_users():
    if not USER_NODES_PATH.exists():
        return {"version": 2, "users": {}}
    try:
        data = json.loads(USER_NODES_PATH.read_text(encoding="utf-8"))
        users = data.get("users")
        if not isinstance(users, dict):
            raise ValueError("users must be an object")
    except (json.JSONDecodeError, OSError, ValueError):
        return {"version": 2, "users": {}}
    # 迁移旧扁平结构（user 直接挂 node_id）-> langs.english
    migrated = False
    for rec in users.values():
        if isinstance(rec, dict) and "langs" not in rec and rec.get("node_id"):
            rec["langs"] = {"english": {"node_id": rec.get("node_id"),
                                        "node_secret": rec.get("node_secret"),
                                        "claim_url": rec.get("claim_url"),
                                        "created_at": rec.get("created_at")}}
            for key in ("node_id", "node_secret", "claim_url", "created_at"):
                rec.pop(key, None)
            migrated = True
    data["version"] = 2
    if migrated:
        _save_users(data)
    return data


def _save_users(data):
    tmp = USER_NODES_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(USER_NODES_PATH)


def ensure_user_record(display_name):
    """确保用户存在（仅身份壳，不建任何语种 node）。"""
    key = _user_key(display_name)
    if not key:
        raise ValueError("无效的用户名称")
    with _userlock:
        data = _load_users()
        rec = data["users"].get(key)
        if not rec:
            rec = {"display_name": display_name, "langs": {}}
            data["users"][key] = rec
            _save_users(data)
        return dict(rec)


def ensure_user_lang_node(display_name, lang):
    """懒注册：返回 (user, lang) 的专属 node，没有就现注册。"""
    key, lang = _user_key(display_name), lang_ok(lang)
    if not key:
        raise ValueError("无效的用户名称")
    with _userlock:
        data = _load_users()
        rec = data["users"].setdefault(key, {"display_name": display_name, "langs": {}})
        rec.setdefault("display_name", display_name)
        rec.setdefault("langs", {})
        existing = rec["langs"].get(lang)
        if existing and existing.get("node_id") and existing.get("node_secret"):
            return dict(existing), False
        client = E.EvoMapClient()
        client.node_id = None
        client.node_secret = None
        alias = f"coach-{lang}-" + hashlib.sha256((key + "::" + lang).encode("utf-8")).hexdigest()[:8]
        resp = client.register(name=alias, model=pick_model(os.environ.get("SILICONFLOW_MODEL")))
        node = {"node_id": client.node_id, "node_secret": client.node_secret,
                "claim_url": resp.get("claim_url"),
                "created_at": datetime.datetime.now().isoformat(timespec="seconds")}
        rec["langs"][lang] = node
        _save_users(data)
        return dict(node), True


def get_lang_node(display_name, lang):
    rec = _load_users().get("users", {}).get(_user_key(display_name))
    if not rec:
        return None
    return (rec.get("langs") or {}).get(lang_ok(lang))


def client_for(display_name, lang):
    node = get_lang_node(display_name, lang)
    if not node or not node.get("node_id") or not node.get("node_secret"):
        return None
    c = E.EvoMapClient()
    c.node_id = node["node_id"]
    c.node_secret = node["node_secret"]
    return c


def node_index():
    """node_id -> (display_name, lang)，供社交匹配显示。"""
    idx = {}
    for rec in _load_users().get("users", {}).values():
        for lang, node in (rec.get("langs") or {}).items():
            if node.get("node_id"):
                idx[node["node_id"]] = (rec.get("display_name"), lang)
    return idx


# --------------------------------------------------------------------- LLM
def _key():
    k = os.environ.get("SILICONFLOW_API_KEY")
    if not k:
        raise RuntimeError("SILICONFLOW_API_KEY not set，请先配置 english_coach/.env")
    return k


def llm(messages, model=None, temperature=0.3):
    body = {"model": pick_model(model), "messages": messages, "temperature": temperature,
            "enable_thinking": False, "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(f"{BASE}/chat/completions", data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {_key()}"}, method="POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.loads(r.read().decode("utf-8"))
    u = data.get("usage", {})
    usage = {"prompt": u.get("prompt_tokens", 0), "completion": u.get("completion_tokens", 0),
             "total": u.get("total_tokens", 0)}
    return data["choices"][0]["message"]["content"], usage


def llm_stream(messages, model, usage_holder):
    body = {"model": pick_model(model), "messages": messages, "temperature": 0.5, "stream": True,
            "stream_options": {"include_usage": True},
            "enable_thinking": False, "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(f"{BASE}/chat/completions", data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {_key()}"}, method="POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                obj = json.loads(payload)
            except json.JSONDecodeError:
                continue
            if obj.get("usage"):
                u = obj["usage"]
                usage_holder["u"] = {"prompt": u.get("prompt_tokens", 0),
                                     "completion": u.get("completion_tokens", 0),
                                     "total": u.get("total_tokens", 0)}
            for ch in obj.get("choices", []):
                delta = (ch.get("delta") or {}).get("content")
                if delta:
                    yield delta


# --------------------------------------------------------------- logging
LOG_PATH = HERE / "chat_log.jsonl"
_loglock = threading.Lock()


def _totals():
    t = {"prompt": 0, "completion": 0, "total": 0}
    if LOG_PATH.exists():
        for line in LOG_PATH.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            for k in t:
                t[k] += e.get("tokens", {}).get(k, 0)
    return t


TOTALS = _totals()


def log_event(entry):
    with _loglock:
        for k in TOTALS:
            TOTALS[k] += entry.get("tokens", {}).get(k, 0)
        ordered = {"chat_id": entry.get("chat_id"),
                   "ts": datetime.datetime.now().isoformat(timespec="seconds")}
        ordered.update({k: v for k, v in entry.items() if k != "chat_id"})
        ordered["cumulative_tokens"] = dict(TOTALS)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(ordered, ensure_ascii=False) + "\n")
        print(f"[{ordered.get('mode')}] {ordered.get('lang', '')} tok={ordered.get('tokens', {}).get('total', 0)} "
              f"累计={TOTALS['total']} :: chat={ordered.get('chat_id')} {str(ordered.get('text', ''))[:24]}")


def previous_publish(chat_id, lang):
    """发布幂等：同一会话即使刷新页面也不重复发。"""
    if not chat_id or not LOG_PATH.exists():
        return None
    for line in reversed(LOG_PATH.read_text(encoding="utf-8").splitlines()):
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if (event.get("chat_id") == chat_id and event.get("lang") == lang
                and event.get("mode") == "coach_publish"
                and event.get("published")):
            return {"published": True, "already_published": True,
                    "decision": event.get("decision"), "asset_id": event.get("asset_id"),
                    "version": event.get("version")}
    return None


# --------------------------------------------------------- EvoMap 画像存取
def _aid(asset):
    obj = {k: v for k, v in asset.items() if k != "asset_id"}
    canon = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(canon.encode("utf-8")).hexdigest()


def _profile_of(asset, lang):
    """从 Capsule 解析出本语种画像；非本语种返回 None。"""
    lang = lang_ok(lang)
    if asset.get("asset_type") != "Capsule":
        return None
    if str(asset.get("status", "")).lower() in {"revoked", "delisted"}:
        return None
    p = asset.get("payload") or {}
    trig = p.get("trigger") or []
    trigger_text = asset.get("trigger_text") or ""
    is_current = PROFILE_TAG in trig or PROFILE_TAG in trigger_text
    is_legacy_english = (
        lang == "english"
        and (LEGACY_ENGLISH_PROFILE_TAG in trig or LEGACY_ENGLISH_PROFILE_TAG in trigger_text)
    )
    if not is_current and not is_legacy_english:
        return None
    content = p.get("content")
    if not content:
        return None
    try:
        prof = sanitize_profile(json.loads(content))
    except (json.JSONDecodeError, TypeError, ValueError):
        return None
    # 旧版英语画像没有 language 字段；只对 English 做向后兼容。
    if (prof.get("language") or DEFAULT_LANG) != lang:
        return None
    return prof


def pull_latest_profile(client, lang, strict=False):
    """该 node 本语种的最新画像；无则默认起步画像。"""
    try:
        r = client.published_by_me(status="all", fields="content,trigger,summary", limit=200)
    except Exception:          # noqa: BLE001
        if strict:
            raise
        return dict(DEFAULT_PROFILE), 0, None
    found = []
    for a in r.get("assets", []):
        if a.get("source_node_id") != client.node_id:
            continue
        prof = _profile_of(a, lang)
        if prof is None:
            continue
        found.append(((prof.get("version") or 0, a.get("created_at") or ""), prof, a))
    if not found:
        return dict(DEFAULT_PROFILE), 0, None
    found.sort(key=lambda x: x[0], reverse=True)
    asset = found[0][2]
    prof = found[0][1]
    info = {"asset_id": asset.get("asset_id"), "asset_type": asset.get("asset_type"),
            "status": asset.get("status"), "summary": (asset.get("payload") or {}).get("summary"),
            "source_node_id": asset.get("source_node_id"), "version": prof.get("version"),
            "language": prof.get("language"), "profile": prof}
    return prof, len(found), info


# --------------------------------------------------- 社交匹配（同语种）
def _norm_tag(s):
    return re.sub(r"[\s\-_/.,]", "", str(s or "").strip().lower())


def level_rank(level, lang):
    scale = LANGS[lang_ok(lang)]["scale"]
    s = re.sub(r"[\s_-]+", "", str(level or "").lower())
    if scale == "CEFR":
        match = re.search(r"(a1|a2|b1|b2|c1|c2)", s)
        return (_LEVELS[scale].get(match.group(1)) if match else None), 6
    if scale == "JLPT":
        match = re.search(r"n([1-5])", s)
        return (6 - int(match.group(1)) if match else None), 5
    match = re.search(r"(?:topik)?([1-6])(?:급)?", s)
    return (int(match.group(1)) if match else None), 6


def similarity(me, other, lang):
    """0-100 = 兴趣重合 70% + 同体系水平接近 30%；返回 (score, 共同兴趣原文标签)。"""
    a_raw = me.get("interests") or []
    a_norm = [_norm_tag(x) for x in a_raw if _norm_tag(x)]
    b_norm = [_norm_tag(x) for x in (other.get("interests") or []) if _norm_tag(x)]
    shared = []
    for raw, x in zip(a_raw, a_norm):
        if any(x == y or (len(x) >= 3 and x in y) or (len(y) >= 3 and y in x) for y in b_norm):
            shared.append(raw)
    union = set(a_norm) | set(b_norm)
    inter = (len({_norm_tag(s) for s in shared}) / len(union)) if union else 0.0
    ra, span = level_rank(me.get("level"), lang)
    rb, _ = level_rank(other.get("level"), lang)
    lvl = (1 - abs(ra - rb) / max(1, span - 1)) if (ra and rb) else 0.5
    return round(100 * (0.7 * inter + 0.3 * lvl)), shared


def pull_all_latest_profiles(client, lang):
    """账号级 published-by-me -> 每个 source_node 的最新【本语种】画像列表。"""
    try:
        r = client.published_by_me(status="all", fields="content,trigger,summary", limit=500)
    except Exception:          # noqa: BLE001
        return []
    by_node = {}
    for a in r.get("assets", []):
        prof = _profile_of(a, lang)
        if prof is None:
            continue
        node = a.get("source_node_id")
        ver = prof.get("version") or 0
        cur = by_node.get(node)
        if not cur or ver > cur[0]:
            by_node[node] = (ver, prof, a)
    idx = node_index()
    out = []
    for node, (ver, prof, a) in by_node.items():
        name, mapped_lang = idx.get(node, (None, None))
        if mapped_lang != lang_ok(lang):
            continue
        out.append({"node_id": node, "display_name": name, "profile": prof,
                    "asset_id": a.get("asset_id"), "status": a.get("status")})
    return out


def profile_bundle(profile, lang):
    lang = lang_ok(lang)
    content = json.dumps(profile, ensure_ascii=False)
    ver, lvl = profile.get("version"), profile.get("level", "")
    label = LANGS[lang]["label"]
    model = pick_model(None)
    gene = {
        "type": "Gene", "schema_version": SCHEMA_VER, "category": "explore",
        "signals_match": [PROFILE_TAG, f"lang-{lang}", "learner-profile"],
        "summary": f"{label}学习者画像 v{ver}（level {lvl}），用于口语陪练与社交匹配"[:200],
        "strategy": [f"拉取本画像作为{label}陪练的难度与纠错依据，按 level 调整句子复杂度",
                     "刻意复现 target_words 并练习 focus 指定的语法点，内联纠正常错点"],
        "validation": ["node -e \"if(1+1!==2)process.exit(1)\""], "model_name": model,
    }
    gene["asset_id"] = _aid(gene)
    capsule = {
        "type": "Capsule", "schema_version": SCHEMA_VER,
        "trigger": [PROFILE_TAG, f"lang-{lang}", "learner-profile"], "gene": gene["asset_id"],
        "summary": f"{label}学习者画像 v{ver}（{lvl}）：常错 {len(profile.get('weak_grammar', []))} 项、目标词 {len(profile.get('target_words', []))} 个",
        "content": content, "confidence": 0.9,
        "blast_radius": {"files": 1, "lines": max(1, len(content) // 40)},
        "outcome": {"status": "success", "score": 0.9},
        "env_fingerprint": {"platform": "windows", "arch": "amd64"}, "model_name": model,
    }
    capsule["asset_id"] = _aid(capsule)
    event = {
        "type": "EvolutionEvent", "intent": "explore", "capsule_id": capsule["asset_id"],
        "genes_used": [gene["asset_id"]], "outcome": {"status": "success", "score": 0.9},
        "model_name": model,
    }
    event["asset_id"] = _aid(event)
    return [gene, capsule, event]


def publish_profile(profile, client, lang):
    profile = sanitize_profile(profile)
    profile["language"] = lang_ok(lang)
    profile["version"] = int(time.time() * 1000)
    bundle = profile_bundle(profile, lang)
    try:
        decision = client.publish(bundle).get("payload", {}).get("decision", "?")
    except Exception as e:          # noqa: BLE001
        return {"published": False, "msg": f"发布失败：{e}"}
    return {"published": True, "decision": decision, "asset_id": bundle[1]["asset_id"],
            "version": profile["version"], "profile": profile}


# ----------------------------------------------------------- prompts / agent
def build_system(profile, lang):
    """每个语种一套独立模板，绝不混入别的语种。"""
    cfg = LANGS[lang_ok(lang)]
    speak, scale = cfg["speak"], cfg["scale"]
    wg = "; ".join(profile.get("weak_grammar") or []) or "(none yet)"
    tw = ", ".join(profile.get("target_words") or []) or "(none yet)"
    errs = "; ".join(f"{e.get('wrong')}→{e.get('right')}" for e in (profile.get("error_log") or [])[:6]) or "(none yet)"
    interests = ", ".join(profile.get("interests") or []) or "(unknown yet)"
    about = (profile.get("about") or "").strip() or "(nothing on file yet)"
    return (
        f"You are a warm, encouraging {speak} speaking coach for a Chinese learner. "
        f"ALWAYS talk in {speak}. You may add ONE short Chinese hint in (parentheses) when a word is hard, "
        f"but NEVER switch to any other foreign language. Keep replies short (2-4 sentences) and end with a question.\n"
        f"Learner level ({scale}): {profile.get('level')}.\n"
        f"{speak} mistakes to watch and GENTLY correct: {wg}.\n"
        f"Deliberately weave in and reinforce these target words: {tw}.\n"
        f"Known recurring errors: {errs}.\n"
        f"This session focus: {profile.get('focus')}.\n"
        f"What you already know about this learner (use it so they feel remembered, do NOT interrogate): {about}\n"
        f"Their interests — steer the conversation toward these topics naturally: {interests}.\n"
        f"When the learner makes a {speak} mistake, correct it inline in (parentheses) then continue. "
        f"Reference what you remember about them and bring up their interests so it feels personal. "
        f"Adjust difficulty to their level. Be brief and friendly. Stay strictly in {speak}."
    )


def build_peer_context(experiences, lang):
    """把用户主动采用的同语种经验转成受控提示词片段。"""
    lang = lang_ok(lang)
    speak = LANGS[lang]["speak"]
    blocks = []
    for item in experiences if isinstance(experiences, list) else []:
        if not isinstance(item, dict) or require_lang(item.get("language")) != lang:
            continue
        profile = sanitize_profile(item.get("profile") or {})
        grammar = "; ".join(profile.get("weak_grammar") or [])
        words = ", ".join(profile.get("target_words") or [])
        errors = "; ".join(
            f"{error.get('wrong')}→{error.get('right')}"
            for error in (profile.get("error_log") or [])[:8]
        )
        if grammar or words or errors:
            blocks.append(
                f"Shared same-language learning experience #{len(blocks) + 1}: "
                f"grammar patterns [{grammar or 'none'}]; target vocabulary [{words or 'none'}]; "
                f"observed errors [{errors or 'none'}]."
            )
        if len(blocks) >= 3:
            break
    if not blocks:
        return ""
    return (
        "\n\nThe learner explicitly chose to reuse the following anonymized EvoMap experiences:\n"
        + "\n".join(blocks)
        + f"\nNaturally create {speak} questions and short exercises that may expose or practice these "
          "patterns. Do not claim the learner already made these mistakes, do not reveal another "
          "person's identity, and remain strictly in the current language."
    )


def summarize_sys(lang):
    cfg = LANGS[lang_ok(lang)]
    label, scale = cfg["label"], cfg["scale"]
    return (
        f"你是{label}学习分析助手。给你【本次{label}对话记录】和【学习者旧画像】。"
        "请输出一个 JSON：{\"summary_cn\": \"2-3句中文，只讲本语言学习方面的更新（水平/语法/词汇/下轮重点）\", "
        f"\"profile\": {{\"level\":\"用 {scale} 体系粗估\", \"weak_grammar\":[...], \"target_words\":[...], "
        "\"error_log\":[{\"wrong\":...,\"right\":...,\"type\":...}], \"focus\":\"下一轮重点\", "
        f"\"interests\":[\"兴趣/话题标签\"], \"about\":\"一两句记录该用户的基础信息与聊天关键信息\"}}}}。"
        f"规则：wrong/right 用{label}；保留仍相关的旧条目，加入本次新错误/生词/兴趣/个人信息，去掉已掌握的；"
        "interests 是该用户喜欢聊的话题/爱好（用于下次选话题、社交匹配），尽量简短；"
        "about 合并旧 about 与本次新信息。summary_cn 里不要提 interests 或 about。只输出 JSON。"
    )


def _clean_text_list(value, limit=16):
    result, seen = [], set()
    for item in value if isinstance(value, list) else []:
        text = str(item).strip()
        key = text.casefold()
        if text and key not in seen:
            seen.add(key)
            result.append(text[:160])
    return result[:limit]


def sanitize_profile(profile):
    """把模型输出当不可信，强制经验包 schema。"""
    src = profile if isinstance(profile, dict) else {}
    level = str(src.get("level") or DEFAULT_PROFILE["level"]).strip()[:80]
    focus = str(src.get("focus") or DEFAULT_PROFILE["focus"]).strip()[:500]
    about = str(src.get("about") or "").strip()[:600]
    language = require_lang(src.get("language")) if src.get("language") else None
    errors, seen = [], set()
    for item in src.get("error_log") if isinstance(src.get("error_log"), list) else []:
        if not isinstance(item, dict):
            continue
        wrong, right = str(item.get("wrong", "")).strip(), str(item.get("right", "")).strip()
        if not wrong or not right:
            continue
        key = (wrong.casefold(), right.casefold())
        if key in seen:
            continue
        seen.add(key)
        errors.append({"wrong": wrong[:240], "right": right[:240],
                       "type": str(item.get("type", "expression")).strip()[:100]})
    try:
        version = int(src.get("version") or 0)
    except (TypeError, ValueError):
        version = 0
    out = {"version": version, "level": level,
           "weak_grammar": _clean_text_list(src.get("weak_grammar"), 16),
           "target_words": _clean_text_list(src.get("target_words"), 24),
           "error_log": errors[:24], "focus": focus,
           "interests": _clean_text_list(src.get("interests"), 20),
           "about": about}
    if language:
        out["language"] = language
    return out


def summarize_and_update(history, old_profile, model, lang):
    """ReAct 反思：生成更新画像 + 中文总结；JSON 解析失败带错误重试(<=3)。"""
    transcript = "\n".join(f"{m.get('role')}: {m.get('text')}" for m in history if m.get("text"))
    base_user = (f"【学习者旧画像】\n{json.dumps(old_profile, ensure_ascii=False)}\n\n"
                 f"【本次对话记录】\n{transcript}")
    sys_prompt = summarize_sys(lang)
    tok = {"prompt": 0, "completion": 0, "total": 0}
    last_err = None
    for attempt in range(3):
        user = base_user if not last_err else base_user + f"\n\n上次输出的 JSON 无法解析（{last_err}），请只输出合法 JSON。"
        text, usage = llm([{"role": "system", "content": sys_prompt}, {"role": "user", "content": user}], model, 0.2)
        for k in tok:
            tok[k] += usage.get(k, 0)
        mj = re.search(r"\{.*\}", text, re.DOTALL)
        if not mj:
            last_err = "no json"
            continue
        try:
            out = json.loads(mj.group(0))
        except json.JSONDecodeError as e:
            last_err = str(e)
            continue
        prof = out.get("profile") or {}
        if not isinstance(prof, dict):
            last_err = "profile not object"
            continue
        for k, dv in (("level", old_profile.get("level")), ("weak_grammar", []),
                      ("target_words", []), ("error_log", []), ("focus", ""),
                      ("interests", old_profile.get("interests") or []),
                      ("about", old_profile.get("about") or "")):
            prof.setdefault(k, dv)
        prof["language"] = lang_ok(lang)
        prof = sanitize_profile(prof)
        return {"summary": str(out.get("summary_cn") or "已更新画像。")[:1000],
                "profile": prof, "tokens": tok, "react_attempts": attempt + 1}
    fallback = sanitize_profile(old_profile)
    fallback["language"] = lang_ok(lang)
    return {"summary": "（自动总结失败，保留旧画像）", "profile": fallback,
            "tokens": tok, "react_attempts": 3}


# --------------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if "json" in ctype or "html" in ctype else ""))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html", "/coach.html"):
            self._send(200, (HERE / "coach.html").read_bytes(), "text/html")
        elif path == "/back_page.png":
            self._send(200, (HERE / "back_page.png").read_bytes(), "image/png")
        elif path == "/api/models":
            self._send(200, {"models": ALLOWED_MODELS, "default": ALLOWED_MODELS[0]})
        elif path == "/api/languages":
            self._send(200, {"languages": [{"key": k, "label": v["label"], "scale": v["scale"]}
                                           for k, v in LANGS.items()]})
        elif path == "/api/status":
            self._send(200, {"ok": True, "service": "language_coach",
                             "users": len(_load_users().get("users", {})),
                             "langs": list(LANGS)})
        else:
            self._send(404, {"error": "not found"})

    def _read(self):
        n = int(self.headers.get("Content-Length", 0))
        if n > 2_000_000:
            return None
        try:
            return json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return None

    def do_POST(self):
        req = self._read()
        if req is None:
            return self._send(400, {"error": "bad json"})
        try:
            route = {"/api/start": self._start, "/api/identify": self._identify,
                     "/api/select-language": self._select_language,
                     "/api/latest-experience": self._latest_experience,
                     "/api/similar": self._similar,
                     "/api/peer-experience": self._peer_experience,
                     "/api/chat": self._chat,
                     "/api/end": self._end, "/api/publish": self._publish}.get(self.path)
            if route:
                route(req)
            else:
                self._send(404, {"error": "not found"})
        except Exception as e:        # noqa: BLE001
            try:
                self._send(500, {"error": str(e)})
            except Exception:          # noqa: BLE001
                pass

    # ----- 身份 -----
    def _start(self, req):
        greeting = ("你好，我是小智。开始前请先确认身份。\n"
                    "请先说：‘小智小智，我是小雅’。把“小雅”换成你的名字或称呼。")
        log_event({"chat_id": req.get("chat_id"), "mode": "coach_start", "tokens": {}})
        self._send(200, {"identity_required": True, "greeting": greeting})

    def _identify(self, req):
        display_name = parse_identity(req.get("message"))
        if not display_name:
            log_event({"chat_id": req.get("chat_id"), "mode": "coach_identity_rejected",
                       "text": req.get("message"), "tokens": {}})
            self._send(200, {"identified": False,
                             "reply": "请先按这个格式自报身份：小智小智，我是小雅。"})
            return
        ensure_user_record(display_name)
        langs = [{"key": k, "label": v["label"]} for k, v in LANGS.items()]
        log_event({"chat_id": req.get("chat_id"), "mode": "coach_identified",
                   "user_name": display_name, "tokens": {}})
        self._send(200, {"identified": True, "user_name": display_name, "languages": langs,
                         "reply": f"身份确认成功，{display_name}！请选择你今天想练习的语种。"})

    # ----- 选语种（懒注册 + 拉画像 + 建 prompt） -----
    def _select_language(self, req):
        name, lang = req.get("user_name"), require_lang(req.get("lang"))
        if not _user_key(name):
            self._send(403, {"error": "身份尚未确认"})
            return
        if not lang:
            self._send(400, {"error": "不支持或缺少语种"})
            return
        node, created = ensure_user_lang_node(name, lang)
        client = client_for(name, lang)
        if not client:
            raise RuntimeError("用户专属 EvoMap Node 初始化失败")
        try:
            profile, n, latest = pull_latest_profile(client, lang, strict=True)
        except E.EvoMapError as error:
            if error.status != 404:
                raise
            log_event({"chat_id": req.get("chat_id"), "mode": "coach_claim_required",
                       "user_name": name, "lang": lang, "node_id": node.get("node_id"), "tokens": {}})
            self._send(200, {"selected": False, "claim_required": True, "lang": lang,
                             "label": LANGS[lang]["label"], "node_id": node.get("node_id"),
                             "claim_url": node.get("claim_url"),
                             "reply": (f"已为「{name} · {LANGS[lang]['label']}」创建专属 Node。"
                                       "EvoMap 要求账号确认归属，请先绑定，再点“我已完成绑定”。")})
            return
        system_prompt = build_system(profile, lang)
        fresh = profile.get("version", 0) == 0
        label = LANGS[lang]["label"]
        greeting = (f"开始{label}练习吧，{name}！我已经为你准备好专属空间。" if (created or fresh)
                    else f"欢迎回来，{name}！已读取你的{label}画像，本轮重点：{profile.get('focus')}")
        log_event({"chat_id": req.get("chat_id"), "mode": "coach_language_selected",
                   "user_name": name, "lang": lang, "node_id": node.get("node_id"),
                   "profile_version": profile.get("version"), "loaded_packs": n, "tokens": {}})
        self._send(200, {"selected": True, "user_name": name, "lang": lang, "label": label,
                         "node_id": node.get("node_id"), "node_created": created,
                         "profile": profile, "system_prompt": system_prompt,
                         "reply": greeting, "loaded_packs": n, "latest_experience": latest})

    def _latest_experience(self, req):
        name, lang = req.get("user_name"), require_lang(req.get("lang"))
        if not lang:
            self._send(400, {"error": "不支持或缺少语种"})
            return
        client = client_for(name, lang)
        if not client:
            self._send(403, {"error": "请先选择语种"})
            return
        try:
            profile, count, latest = pull_latest_profile(client, lang, strict=True)
        except E.EvoMapError as error:
            if error.status == 404:
                self._send(409, {"error": "专属 Node 尚未完成绑定"})
                return
            raise
        log_event({"chat_id": req.get("chat_id"), "mode": "coach_latest_experience",
                   "user_name": name, "lang": lang, "loaded_packs": count, "tokens": {}})
        self._send(200, {"exists": bool(latest), "count": count, "experience": latest,
                         "profile": profile if latest else None})

    def _similar(self, req):
        name, lang = req.get("user_name"), require_lang(req.get("lang"))
        if not lang:
            self._send(400, {"error": "不支持或缺少语种"})
            return
        client = client_for(name, lang)
        node = get_lang_node(name, lang)
        if not client or not node:
            self._send(403, {"error": "请先选择语种"})
            return
        me_node = node.get("node_id")
        my_profile = sanitize_profile(req.get("profile") or {})
        if not my_profile.get("interests"):
            try:
                mp, _, _ = pull_latest_profile(client, lang, strict=False)
                if mp.get("interests"):
                    my_profile = mp
            except Exception:          # noqa: BLE001
                pass
        results = []
        for o in pull_all_latest_profiles(client, lang):
            if o["node_id"] == me_node:
                continue
            score, shared = similarity(my_profile, o["profile"], lang)
            results.append({"display_name": o["display_name"] or f"用户 {(o['node_id'] or '')[:12]}",
                            "node_id": o["node_id"], "score": score, "shared_interests": shared,
                            "level": o["profile"].get("level"), "asset_id": o["asset_id"]})
        results.sort(key=lambda x: (x["score"], len(x["shared_interests"])), reverse=True)
        log_event({"chat_id": req.get("chat_id"), "mode": "coach_similar", "user_name": name,
                   "lang": lang, "candidates": len(results), "tokens": {}})
        self._send(200, {"lang": lang, "label": LANGS[lang]["label"], "me_level": my_profile.get("level"),
                         "count": len(results), "results": results})

    def _peer_experience(self, req):
        """读取一个同语种候选人的最新画像，只返回学习字段。"""
        name, lang = req.get("user_name"), require_lang(req.get("lang"))
        target_node_id = str(req.get("target_node_id") or "").strip()
        if not lang:
            self._send(400, {"error": "不支持或缺少语种"})
            return
        client = client_for(name, lang)
        own_node = get_lang_node(name, lang) or {}
        mapped_name, mapped_lang = node_index().get(target_node_id, (None, None))
        if not client or not target_node_id:
            self._send(403, {"error": "请先确认身份并选择语种"})
            return
        if target_node_id == own_node.get("node_id") or mapped_lang != lang:
            self._send(403, {"error": "只能获取其他同语种学习者的经验"})
            return
        match = next(
            (item for item in pull_all_latest_profiles(client, lang)
             if item.get("node_id") == target_node_id),
            None,
        )
        if not match:
            self._send(404, {"error": "没有找到该学习者的同语种经验"})
            return
        source = sanitize_profile(match["profile"])
        profile = {
            "language": lang,
            "level": source.get("level"),
            "weak_grammar": source.get("weak_grammar") or [],
            "target_words": source.get("target_words") or [],
            "error_log": source.get("error_log") or [],
            "focus": source.get("focus") or "",
        }
        log_event({"chat_id": req.get("chat_id"), "mode": "coach_peer_experience_viewed",
                   "user_name": name, "lang": lang, "target_node_id": target_node_id,
                   "asset_id": match.get("asset_id"), "tokens": {}})
        self._send(200, {"display_name": mapped_name or "同语种学习者", "lang": lang,
                         "node_id": target_node_id, "asset_id": match.get("asset_id"),
                         "profile": profile})

    # ----- 对话 / 结束 / 发布 -----
    def _chat(self, req):
        name, lang = req.get("user_name"), require_lang(req.get("lang"))
        if not lang:
            self._send(400, {"error": "不支持或缺少语种"})
            return
        if not get_lang_node(name, lang):
            self._send(403, {"error": "请先确认身份并选择语种"})
            return
        system_prompt = req.get("system_prompt") or build_system(dict(DEFAULT_PROFILE), lang)
        peer_context = build_peer_context(req.get("peer_experiences") or [], lang)
        system_prompt += peer_context
        history = req.get("history") or []
        message = (req.get("message") or "").strip()
        model = req.get("model")
        messages = [{"role": "system", "content": system_prompt}]
        for m in history[-12:]:
            messages.append({"role": "assistant" if m.get("role") == "coach" else "user", "content": m.get("text", "")})
        messages.append({"role": "user", "content": message})

        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        holder, full, stream_error = {}, [], None
        try:
            for piece in llm_stream(messages, model, holder):
                full.append(piece)
                self.wfile.write(piece.encode("utf-8"))
                self.wfile.flush()
        except Exception as e:          # noqa: BLE001
            stream_error = str(e)
            if not full:
                msg = "Sorry, temporary problem. Please try again."
                self.wfile.write(msg.encode("utf-8"))
                full.append(msg)
        log_event({"chat_id": req.get("chat_id"), "mode": "coach_chat", "user_name": name, "lang": lang,
                   "model": pick_model(model), "text": message, "reply_len": len("".join(full)),
                   "peer_experiences": len(req.get("peer_experiences") or []),
                   "error": stream_error, "tokens": holder.get("u", {})})

    def _end(self, req):
        name, lang = req.get("user_name"), require_lang(req.get("lang"))
        if not lang:
            self._send(400, {"error": "不支持或缺少语种"})
            return
        if not get_lang_node(name, lang):
            self._send(403, {"error": "请先确认身份并选择语种"})
            return
        res = summarize_and_update(req.get("history") or [], req.get("old_profile") or dict(DEFAULT_PROFILE),
                                   req.get("model"), lang)
        log_event({"chat_id": req.get("chat_id"), "mode": "coach_end", "user_name": name, "lang": lang,
                   "model": pick_model(req.get("model")), "text": res["summary"],
                   "react_attempts": res.get("react_attempts"), "tokens": res.get("tokens", {})})
        self._send(200, {"summary": res["summary"], "new_profile": res["profile"],
                         "react_attempts": res.get("react_attempts")})

    def _publish(self, req):
        name, lang = req.get("user_name"), require_lang(req.get("lang"))
        if not lang:
            self._send(400, {"error": "不支持或缺少语种"})
            return
        client = client_for(name, lang)
        if not client:
            self._send(403, {"error": "请先确认身份并选择语种"})
            return
        prior = previous_publish(req.get("chat_id"), lang)
        if prior:
            self._send(200, prior)
            return
        res = publish_profile(req.get("profile") or {}, client, lang)
        log_event({"chat_id": req.get("chat_id"), "mode": "coach_publish", "user_name": name, "lang": lang,
                   "published": res.get("published"), "decision": res.get("decision"),
                   "asset_id": res.get("asset_id"), "version": res.get("version"), "tokens": {}})
        self._send(200, res)


def main():
    print(f"Language Coach 已启动 → http://localhost:{PORT}")
    print(f"  语种: {', '.join(v['label'] for v in LANGS.values())}（每用户每语种一个独立 node，懒注册）")
    print(f"  用户: {len(_load_users().get('users', {}))}   |   日志: {LOG_PATH}   |   累计 token: {TOTALS['total']}")
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
