"""查看 Language Coach 所有已知 Node 的经验包概况（只读）。

经验包按 Capsule 计数；同时显示 Gene、EvolutionEvent 在内的资产总数。
节点来源：user_nodes.json + english_coach/.env 中尚未映射的 Node。
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cleanup_all as cleanup  # noqa: E402

INACTIVE = cleanup.REVOKED_STATUSES


def load_env_node() -> tuple[str, str] | None:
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
    return (node_id, secret) if node_id and secret else None


def known_nodes():
    rows = list(cleanup.iter_nodes(cleanup.load_users()))
    seen = {node["node_id"] for _, _, node in rows}
    env_node = load_env_node()
    if env_node and env_node[0] not in seen:
        rows.append(("未映射", "unknown", {"node_id": env_node[0], "node_secret": env_node[1]}))
    return rows


def inspect(user: str, lang: str, node: dict) -> dict:
    client = cleanup.client_for(node)
    response = client.published_by_me(
        status="all", fields="content,trigger,summary", limit=500
    )
    # published-by-me 在同账号下可能返回多个 Node；必须按 source_node_id 再过滤。
    assets = [
        asset for asset in response.get("assets", [])
        if asset.get("source_node_id") == client.node_id
    ]
    capsules = [asset for asset in assets if asset.get("asset_type") == "Capsule"]
    active_assets = [
        asset for asset in assets
        if str(asset.get("status", "")).lower() not in INACTIVE
    ]
    active_capsules = [
        asset for asset in capsules
        if str(asset.get("status", "")).lower() not in INACTIVE
    ]
    return {
        "user": user,
        "language": lang,
        "node_id": client.node_id,
        "experience_packages": len(capsules),
        "active_experience_packages": len(active_capsules),
        "total_assets": len(assets),
        "active_assets": len(active_assets),
        "status_counts": dict(sorted(Counter(
            str(asset.get("status") or "unknown").lower() for asset in assets
        ).items())),
    }


def print_table(results: list[dict]) -> None:
    print("经验包 = Capsule；有效 = 未处于 revoked/deleted/removed/delisted。\n")
    print(f"{'身份 · 语种':<22} {'Node ID':<23} {'经验包':>7} {'有效经验':>9} {'全部资产':>9} {'有效资产':>9}  状态")
    print("-" * 112)
    for row in results:
        label = f"{row['user']} · {row['language']}"
        statuses = ", ".join(f"{key}={value}" for key, value in row["status_counts"].items()) or "—"
        print(f"{label:<22} {row['node_id']:<23} {row['experience_packages']:>7} "
              f"{row['active_experience_packages']:>9} {row['total_assets']:>9} "
              f"{row['active_assets']:>9}  {statuses}")
    print("-" * 112)
    print(f"合计 {len(results)} 个 Node：经验包 {sum(x['experience_packages'] for x in results)} 个，"
          f"其中有效 {sum(x['active_experience_packages'] for x in results)} 个；"
          f"全部资产 {sum(x['total_assets'] for x in results)} 个。")


def main() -> int:
    parser = argparse.ArgumentParser(description="只读查看 Language Coach 的 Node/经验包概况")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()
    cleanup.E.configure_logging(False)
    results, errors = [], []
    for user, lang, node in known_nodes():
        try:
            results.append(inspect(user, lang, node))
        except Exception as exc:  # noqa: BLE001
            errors.append({"user": user, "language": lang, "node_id": node.get("node_id"), "error": str(exc)})
    if args.json:
        print(json.dumps({"nodes": results, "errors": errors}, ensure_ascii=False, indent=2))
    else:
        print_table(results)
        for error in errors:
            print(f"✗ {error['user']} · {error['language']} | {error['node_id']}：{error['error']}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
