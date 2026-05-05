"""`iwd` CLI entry point."""

from __future__ import annotations

import logging
from datetime import datetime

import typer
from rich.console import Console
from rich.logging import RichHandler
from rich.table import Table

from india_water_data import __version__
from india_water_data.basins import MAJOR_BASINS, tributaries_for
from india_water_data.client import WrisClient
from india_water_data.collector import Collector
from india_water_data.config import Config
from india_water_data.datasets import DATASETS, get_dataset, list_datasets
from india_water_data.fixtures import TEST_FIXTURES
from india_water_data.locations import STATES_AND_UTS, districts_for
from india_water_data.progress import Progress

app = typer.Typer(
    name="iwd",
    help="Python client + CLI for the India Water Resources Information System (WRIS).",
    no_args_is_help=True,
)
console = Console()


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(message)s",
        handlers=[RichHandler(console=console, show_time=True, show_path=False)],
    )


@app.command()
def version() -> None:
    """Show version and exit."""
    console.print(f"india-water-data {__version__}")


@app.command("list-datasets")
def list_datasets_cmd(
    hierarchy: str = typer.Option(None, "--hierarchy", "-h", help="admin | basin"),
) -> None:
    """List every WRIS dataset endpoint this client knows about."""
    table = Table(title="India-WRIS datasets")
    table.add_column("Slug", style="cyan")
    table.add_column("Name")
    table.add_column("Hierarchy", style="magenta")
    table.add_column("Default agencies")
    table.add_column("Path", style="dim")
    for d in list_datasets(hierarchy):
        table.add_row(d.slug, d.name, d.hierarchy, ", ".join(d.default_agencies), d.path)
    console.print(table)


@app.command()
def collect(
    dataset: str = typer.Argument(..., help="Dataset slug. Run `iwd list-datasets`."),
    state: str = typer.Option(None, "--state", help="State name (admin hierarchy)."),
    district: str = typer.Option(None, "--district", help="District name (admin)."),
    all_districts: bool = typer.Option(False, "--all-districts", help="Iterate every known district in --state."),
    basin: str = typer.Option(None, "--basin", help="Basin name (basin hierarchy)."),
    tributary: str = typer.Option(None, "--tributary", help="Tributary name (basin)."),
    agency: list[str] = typer.Option(None, "--agency", help="Override default agency. Repeatable."),
    from_date: str = typer.Option(..., "--from", help="Start date YYYY-MM-DD."),
    to_date: str = typer.Option(
        datetime.now().strftime("%Y-%m-%d"), "--to", help="End date YYYY-MM-DD."
    ),
    months: int = typer.Option(12, "--chunk-months", help="Date chunk size."),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Collect data for a dataset across one or many locations."""
    _setup_logging(verbose)
    cfg = Config.from_env()
    ds = get_dataset(dataset)

    if ds.hierarchy == "admin":
        if not state:
            raise typer.BadParameter("--state is required for admin-hierarchy datasets.")
        if all_districts:
            districts = districts_for(state)
            if not districts:
                raise typer.BadParameter(
                    f"No district seed list for '{state}'. Pass --district explicitly."
                )
            pairs = [(state, d) for d in districts]
        elif district:
            pairs = [(state, district)]
        else:
            raise typer.BadParameter("Pass --district NAME or --all-districts.")
    else:
        if not basin:
            raise typer.BadParameter("--basin is required for basin-hierarchy datasets.")
        if not tributary:
            raise typer.BadParameter(
                "--tributary is required (no tributary seed data yet)."
            )
        pairs = [(basin, tributary)]

    agencies = tuple(agency) if agency else ds.default_agencies
    console.print(
        f"[bold]Dataset:[/bold] {ds.name}  "
        f"[bold]Locations:[/bold] {len(pairs)}  "
        f"[bold]Agencies:[/bold] {', '.join(agencies)}"
    )

    collector = Collector(ds, cfg)
    try:
        stats = collector.collect_many(pairs, agencies, from_date, to_date, months)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted — progress saved. Re-run to resume.[/yellow]")
        stats = collector.stats

    console.print(
        f"[green]Done.[/green] Requests: {stats.requests}  "
        f"OK: {stats.successful}  Fail: {stats.failed}  "
        f"Records: {stats.records:,}  Locations done: {stats.locations_done}"
    )


@app.command()
def status(
    dataset: str = typer.Option(None, "--dataset", help="Limit to one dataset slug."),
) -> None:
    """Show progress across collected datasets."""
    cfg = Config.from_env()
    progress_dir = cfg.data_dir / "progress"
    if not progress_dir.exists():
        console.print("[yellow]No progress yet.[/yellow]")
        return
    table = Table(title="Collection progress")
    table.add_column("Dataset", style="cyan")
    table.add_column("Locations done", justify="right")
    table.add_column("Records", justify="right")
    table.add_column("Last updated", style="dim")
    for path in sorted(progress_dir.glob("*.json")):
        slug = path.stem
        if dataset and slug != dataset:
            continue
        p = Progress(path)
        table.add_row(
            slug,
            str(p.total_completed()),
            f"{p.total_records():,}",
            p._state.get("last_updated", "?"),
        )
    console.print(table)


@app.command("list-states")
def list_states_cmd() -> None:
    """List the 28 states + 8 UTs (admin hierarchy)."""
    for s in STATES_AND_UTS:
        seeded = "✓" if districts_for(s) else " "
        console.print(f"  [{seeded}] {s}")
    console.print("\n[dim]✓ = district seed list bundled. Others need --district NAME.[/dim]")


@app.command("list-basins")
def list_basins_cmd() -> None:
    """List India's major river basins (basin hierarchy)."""
    for b in MAJOR_BASINS:
        seeded = "✓" if tributaries_for(b) else " "
        console.print(f"  [{seeded}] {b}")
    console.print("\n[dim]No tributary seed data yet — pass --tributary NAME.[/dim]")


@app.command()
def ui(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8000, "--port", "-p"),
    no_browser: bool = typer.Option(False, "--no-browser", help="Don't auto-open the browser."),
    reload: bool = typer.Option(False, "--reload", help="Auto-reload on code changes (dev only)."),
) -> None:
    """Launch the web dashboard at http://localhost:8000."""
    try:
        import uvicorn  # noqa: F401
    except ImportError:
        console.print(
            "[red]The dashboard needs UI extras.[/red]\n"
            'Install: [bold]pip install india-water-data[ui][/bold]'
        )
        raise typer.Exit(code=1)

    url = f"http://{host}:{port}"
    console.print(f"[green]Dashboard:[/green] {url}")
    if not no_browser:
        import threading
        import webbrowser
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    import uvicorn  # noqa: E402
    uvicorn.run(
        "india_water_data.ui.app:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
    )


@app.command("ai-test")
def ai_test_cmd() -> None:
    """Verify your AI provider/model/key are configured correctly."""
    try:
        from india_water_data.ai import AIClient
        ai = AIClient()
        reply = ai.test()
        console.print(f"[green]OK[/green] — provider={ai.config.ai_provider} model={ai.config.ai_model}")
        console.print(f"Reply: [bold]{reply.strip()}[/bold]")
    except Exception as exc:
        console.print(f"[red]FAIL[/red]: {exc}")
        raise typer.Exit(code=1)


@app.command()
def resolve(
    text: str = typer.Argument(..., help='Natural-language query, e.g. "rainfall in Pune last year".'),
    no_ai: bool = typer.Option(False, "--no-ai", help="Skip AI fallback; alias/fuzzy only."),
    as_collect_args: bool = typer.Option(
        False, "--as-collect-args",
        help="Print a `iwd collect ...` shell command for the resolved query.",
    ),
) -> None:
    """Resolve a free-text query into exact WRIS parameters."""
    from india_water_data.resolver import resolve as resolve_fn
    try:
        rq = resolve_fn(text, use_ai=not no_ai)
    except Exception as exc:
        console.print(f"[red]Could not resolve:[/red] {exc}")
        raise typer.Exit(code=1)

    if as_collect_args:
        if rq.hierarchy == "admin":
            cmd = (
                f'iwd collect {rq.dataset_slug} '
                f'--state "{rq.geo}" --district "{rq.sub_geo}"'
            )
        else:
            cmd = (
                f'iwd collect {rq.dataset_slug} '
                f'--basin "{rq.geo}" --tributary "{rq.sub_geo}"'
            )
        if rq.start_date and rq.end_date:
            cmd += f' --from {rq.start_date} --to {rq.end_date}'
        console.print(cmd)
        return

    table = Table(title="Resolved query")
    table.add_column("Field", style="cyan")
    table.add_column("Value")
    for k, v in rq.to_dict().items():
        table.add_row(k, str(v) if v is not None else "[dim]—[/dim]")
    console.print(table)


@app.command("test-endpoints")
def test_endpoints_cmd(
    dataset: str = typer.Option(None, "--dataset", help="Probe one dataset slug only."),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Probe each WRIS endpoint with a known-good fixture and report status.

    Use this to verify your installation, network reachability, and which
    endpoints currently have data. Each probe is a small (5-record) request.
    """
    _setup_logging(verbose)
    cfg = Config.from_env()
    client = WrisClient(cfg)

    targets = [DATASETS[dataset]] if dataset else list(DATASETS.values())
    if dataset and dataset not in DATASETS:
        raise typer.BadParameter(f"Unknown dataset '{dataset}'.")

    table = Table(title="Endpoint diagnostic")
    table.add_column("Slug", style="cyan")
    table.add_column("Status", style="bold")
    table.add_column("Records", justify="right")
    table.add_column("API message", style="dim")
    table.add_column("Probe", style="dim")

    ok = no_data = errored = skipped = 0
    for ds in targets:
        fx = TEST_FIXTURES.get(ds.slug)
        if not fx:
            table.add_row(ds.slug, "[yellow]SKIP[/yellow]", "-", "no fixture", "-")
            skipped += 1
            continue
        geo, sub_geo, agency, days = fx
        end = datetime.now()
        start = end.replace(year=end.year - (days // 365)) if days >= 365 else end
        params = {
            ds.geo_field: geo,
            ds.sub_geo_field: sub_geo,
            "agencyName": agency,
            "startdate": start.strftime("%Y-%m-%d"),
            "enddate": end.strftime("%Y-%m-%d"),
            "download": "false",
            "page": 0,
            "size": 5,
        }
        resp = client.post_dataset(ds.path, params)
        probe_str = f"{geo}/{sub_geo}/{agency}"
        if resp is None:
            table.add_row(ds.slug, "[red]ERROR[/red]", "-", "HTTP failure", probe_str)
            errored += 1
        else:
            records = resp.get("data") or []
            msg = resp.get("message", "")
            if records:
                table.add_row(ds.slug, "[green]OK[/green]", str(len(records)), msg, probe_str)
                ok += 1
            else:
                table.add_row(ds.slug, "[yellow]NO_DATA[/yellow]", "0", msg, probe_str)
                no_data += 1

    console.print(table)
    console.print(
        f"[green]OK:[/green] {ok}  "
        f"[yellow]NO_DATA:[/yellow] {no_data}  "
        f"[red]ERROR:[/red] {errored}  "
        f"SKIP: {skipped}  "
        f"TOTAL: {len(targets)}"
    )
    if errored:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
