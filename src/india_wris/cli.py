"""`wris` CLI entry point."""

from __future__ import annotations

import logging
from datetime import datetime

import typer
from rich.console import Console
from rich.logging import RichHandler
from rich.table import Table

from india_wris import __version__
from india_wris.basins import MAJOR_BASINS, tributaries_for
from india_wris.collector import Collector
from india_wris.config import Config
from india_wris.datasets import DATASETS, get_dataset, list_datasets
from india_wris.locations import STATES_AND_UTS, districts_for
from india_wris.progress import Progress

app = typer.Typer(
    name="wris",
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
    console.print(f"india-wris {__version__}")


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
    dataset: str = typer.Argument(..., help="Dataset slug. Run `wris list-datasets`."),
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


if __name__ == "__main__":
    app()
