"""撤销 Language Coach 所有本地映射 Node 发布的经验资产。

EvoMap 的清空语义是 self-revoke：资产停止发布和分发，但服务端可能保留
审计历史。脚本保留 user_nodes.json 映射，不创建、删除或遗忘任何 Node。

用法：
    python cleanup_all.py                         # 只预览
    python cleanup_all.py --apply                 # 交互确认后撤销
    python cleanup_all.py --apply --confirm "REVOKE ALL EXPERIENCES"
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
USER_NODES = HERE / "user_nodes.json"
CONFIRM_TEXT = "REVOKE ALL EXPERIENCES"
REVOKED_STATUSES = {"revoked", "deleted", "removed", "delisted"}
TYPE_ORDER = {"EvolutionEvent": 0, "Capsule": 1, "Gene": 2}

import evomap_client as E  # noqa: E402


def load_users() -> dict:
    if not USER_NODES.exists():
        return {"version": 2, "users": {}}
    try:
        data = json.loads(USER_NODES.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"无法读取 {USER_NODES}: {exc}") from exc
    if not isinstance(data.get("users"), dict):
        raise RuntimeError(f"{USER_NODES} 格式错误：users 必须是对象")
    return data


def iter_nodes(data: dict):
    """兼容 v1 扁平结构和 v2 user × lang 结构，并按 node_id 去重。"""
    seen = set()
    for user_key, record in data.get("users", {}).items():
        if not isinstance(record, dict):
            continue
        display_name = record.get("display_name") or user_key
        entries = (record.get("langs") or {}).items() if isinstance(record.get("langs"), dict) \
            else [("english (旧数据)", record)]
        for lang, node in entries:
            node_id = node.get("node_id") if isinstance(node, dict) else None
            if node_id and node_id not in seen:
                seen.add(node_id)
                yield display_name, lang, node


def load_env_node() -> dict | None:
    """读取 english_coach/.env 中未映射的历史 Node。"""
    path = HERE / ".env"
    if not path.exists():
        return None
    values = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    node_id, secret = values.get("EVOMAP_NODE_ID"), values.get("EVOMAP_NODE_SECRET")
    if not node_id or not secret:
        return None
    return {"node_id": node_id, "node_secret": secret}


def all_known_nodes(data: dict):
    """映射 Node + .env 未映射 Node，按 node_id 去重。"""
    rows = list(iter_nodes(data))
    seen = {node["node_id"] for _, _, node in rows}
    env_node = load_env_node()
    if env_node and env_node["node_id"] not in seen:
        rows.append(("未映射", "unknown", env_node))
    return rows


def client_for(node: dict) -> E.EvoMapClient:
    if not node.get("node_secret"):
        raise RuntimeError("缺少 node_secret")
    client = E.EvoMapClient()
    client.node_id = node["node_id"]
    client.node_secret = node["node_secret"]
    return client


def load_active_assets(client: E.EvoMapClient) -> list[dict]:
    response = client.published_by_me(
        status="all", fields="content,trigger,summary", limit=500
    )
    assets = [
        asset for asset in response.get("assets", [])
        # 此接口在同账号下可能返回其他 Node 的资产，必须二次隔离。
        if asset.get("source_node_id") == client.node_id
        if str(asset.get("status", "")).lower() not in REVOKED_STATUSES
    ]
    # 先撤销引用方，再撤销被引用的 Capsule/Gene。
    assets.sort(key=lambda asset: TYPE_ORDER.get(asset.get("asset_type"), 99))
    return assets


def asset_label(asset: dict) -> str:
    payload = asset.get("payload") or {}
    return str(asset.get("summary") or payload.get("summary") or asset.get("trigger_text") or "—")


def revoke(client: E.EvoMapClient, asset: dict, reason: str) -> dict:
    """调用线上实际使用的 EvoMap self-revoke 混合 envelope。"""
    asset_id = asset["asset_id"]
    envelope = client._envelope(  # noqa: SLF001
        "revoke", {"asset_id": asset_id, "reason": reason}, authed=True
    )
    envelope["asset_id"] = asset_id
    envelope["reason"] = reason
    return client._request(  # noqa: SLF001
        "POST", "/a2a/asset/self-revoke", body=envelope, authed=True
    )


def collect(nodes: list[tuple[str, str, dict]]):
    plans, errors = [], []
    for user, lang, node in nodes:
        try:
            client = client_for(node)
            plans.append((user, lang, client, load_active_assets(client)))
        except Exception as exc:  # noqa: BLE001
            errors.append((user, lang, node.get("node_id"), str(exc)))
    return plans, errors


def print_plan(plans, errors) -> int:
    total = 0
    for user, lang, client, assets in plans:
        print(f"\n{user} · {lang} | {client.node_id} | 可撤销资产 {len(assets)} 个")
        for asset in assets:
            print(f"  {asset.get('asset_type', '?'):<14} {asset.get('asset_id')}  {asset_label(asset)[:55]}")
        total += len(assets)
    for user, lang, node_id, error in errors:
        print(f"\n✗ {user} · {lang} | {node_id} | 查询失败：{error}")
    print(f"\n合计：{len(plans)} 个可访问 Node，{total} 个待撤销资产，{len(errors)} 个 Node 查询失败。")
    return total


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="撤销 Language Coach 全部 Node 发布的经验资产（保留 Node 映射）"
    )
    parser.add_argument("--apply", action="store_true", help="实际执行远端 self-revoke")
    parser.add_argument("--confirm", default="", help=f"非交互确认文字：{CONFIRM_TEXT!r}")
    parser.add_argument("--reason", default="user_requested", help="撤销原因")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    E.configure_logging(False)
    nodes = list(all_known_nodes(load_users()))
    if not nodes:
        print("user_nodes.json 中没有 Node 映射。")
        return 0
    plans, errors = collect(nodes)
    total = print_plan(plans, errors)
    if not args.apply:
        print("\n当前为预览模式，没有撤销任何资产，也没有修改本地映射。")
        print("执行：python cleanup_all.py --apply")
        return 1 if errors else 0
    if not total:
        print("没有需要撤销的资产。")
        return 1 if errors else 0
    if args.confirm:
        answer = args.confirm
    else:
        answer = input(f"\n请输入 {CONFIRM_TEXT} 确认，其他输入取消：").strip()
    if answer != CONFIRM_TEXT:
        print("已取消，没有撤销任何资产。")
        return 2

    succeeded, failed = 0, []
    stop = False
    for user, lang, client, assets in plans:
        for asset in assets:
            asset_id = asset["asset_id"]
            try:
                revoke(client, asset, args.reason)
                print(f"✓ {user} · {lang} | 已撤销 {asset_id}")
                succeeded += 1
            except E.EvoMapError as exc:
                print(f"✗ {user} · {lang} | {asset_id}: HTTP {exc.status} {exc.body}")
                failed.append(asset_id)
                body = exc.body if isinstance(exc.body, dict) else {}
                if exc.status == 429 and body.get("error") == "delist_daily_limit_exceeded":
                    print("EvoMap 今日撤销额度已用完；请额度重置后重新运行，已撤销资产会自动跳过。")
                    stop = True
                    break
            except OSError as exc:
                print(f"✗ {user} · {lang} | {asset_id}: 网络失败 {exc}")
                failed.append(asset_id)
        if stop:
            break

    print(f"\n完成：成功撤销 {succeeded}，失败 {len(failed)}。Node 映射保持不变。")
    return 1 if failed or errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
