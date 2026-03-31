"""
Unified health check — runs all MCP checks in one command.

Usage:
    python helpers/health_check.py           # full check (gateway + hub)
    python helpers/health_check.py --gateway # gateway only
    python helpers/health_check.py --hub     # hub only

Output:
    Servers table → gateway tool results → hub tool results → final summary.
    Works regardless of how many servers or tools are registered.
    New servers/tools are automatically discovered — nothing to change here.
"""
import asyncio
import sys
from helpers.list_mcp_servers import fetch_servers, print_servers
from helpers.test_external_mcp_tools import run_checks as gateway_checks
from helpers.test_hub_mcp_tools import run_checks as hub_checks

DIVIDER = "=" * 130


def _print_header(title: str) -> None:
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def _print_summary(label: str, results: list[dict]) -> None:
    if not results:
        return
    ok      = sum(1 for r in results if r["status"] == "ok")
    broken  = sum(1 for r in results if r["status"] == "known_broken")
    errors  = sum(1 for r in results if r["status"] in ("error", "fail"))
    print(f"  {label:<30} ✅ {ok} ok  |  ⚠ {broken} known broken  |  ❌ {errors} errors  |  {len(results)} total")


async def main(run_gateway: bool = True, run_hub: bool = True) -> None:
    gateway_results: list[dict] = []
    hub_results:     list[dict] = []

    if run_gateway:
        _print_header("REGISTERED MCP SERVERS")
        try:
            servers = fetch_servers()
            print_servers(servers)
        except Exception as exc:
            print(f"Could not fetch server list: {exc}")

        _print_header("GATEWAY TOOL HEALTH CHECK")
        try:
            gateway_results = await gateway_checks()
        except Exception as exc:
            print(f"Gateway check failed: {exc}")

    if run_hub:
        _print_header("HUB TOOL HEALTH CHECK  (local server)")
        try:
            hub_results = await hub_checks()
        except Exception as exc:
            print(f"Hub check failed: {exc}")

    _print_header("FINAL SUMMARY")
    _print_summary("Gateway (external) tools", gateway_results)
    _print_summary("Hub (local) tools",        hub_results)

    all_results = gateway_results + hub_results
    if all_results:
        ok     = sum(1 for r in all_results if r["status"] == "ok")
        broken = sum(1 for r in all_results if r["status"] == "known_broken")
        errors = sum(1 for r in all_results if r["status"] in ("error", "fail"))
        print(f"\n  {'TOTAL':<30} ✅ {ok} ok  |  ⚠ {broken} known broken  |  ❌ {errors} errors  |  {len(all_results)} total")
    print()


if __name__ == "__main__":
    args = sys.argv[1:]
    run_gateway = "--hub"     not in args  # skip gateway only if --hub flag passed alone
    run_hub     = "--gateway" not in args  # skip hub only if --gateway flag passed alone
    if "--gateway" in args:
        run_gateway, run_hub = True, False
    if "--hub" in args:
        run_gateway, run_hub = False, True
    asyncio.run(main(run_gateway=run_gateway, run_hub=run_hub))
