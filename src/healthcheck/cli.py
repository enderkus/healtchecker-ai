"""healthchecker-ai command-line interface."""

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from healthcheck import __version__
from healthcheck.collectors import get_registry  # import to populate the registry
from healthcheck.config import AppConfig

app = typer.Typer(
    name="healthcheck",
    help="Generate Linux assessment reports with Semantic Kernel and a local LLM.",
    add_completion=False,
    no_args_is_help=True,
)
console = Console()


def _load_config(config_path: Optional[str]) -> AppConfig:
    try:
        return AppConfig.load(config_path)
    except Exception as exc:  # noqa: BLE001
        console.print(f"[red]Failed to load configuration:[/red] {exc}")
        raise typer.Exit(code=1)


@app.command()
def version() -> None:
    """Show version information."""
    console.print(f"healthchecker-ai v{__version__}")


@app.command()
def collectors() -> None:
    """List registered collectors."""
    table = Table(title="Registered Collectors")
    table.add_column("Name", style="cyan")
    table.add_column("Category", style="green")
    table.add_column("Title")
    for name, cls in get_registry().items():
        table.add_row(name, cls.category, cls.title)
    console.print(table)


@app.command()
def targets(
    config: Optional[str] = typer.Option(None, "--config", "-c", help="Path to the configuration file."),
) -> None:
    """List targets defined in the configuration."""
    cfg = _load_config(config)
    table = Table(title="Defined Targets")
    table.add_column("Name", style="cyan")
    table.add_column("Mode", style="green")
    table.add_column("Detail")
    for name, tgt in cfg.targets.items():
        detail = "local machine" if tgt.mode.value == "local" else f"{tgt.username}@{tgt.host}:{tgt.port}"
        table.add_row(name, tgt.mode.value, detail)
    console.print(table)


@app.command("check-llm")
def check_llm(
    config: Optional[str] = typer.Option(None, "--config", "-c", help="Path to the configuration file."),
) -> None:
    """Test the connection to the local LLM."""
    cfg = _load_config(config)
    console.print(f"LLM endpoint: [cyan]{cfg.llm.base_url}[/cyan] model: [cyan]{cfg.llm.model_id}[/cyan]")

    async def _ping() -> str:
        from semantic_kernel.connectors.ai.open_ai import OpenAIChatPromptExecutionSettings
        from semantic_kernel.contents import ChatHistory

        from healthcheck.kernel.factory import build_chat_service

        service = build_chat_service(cfg.llm)
        history = ChatHistory()
        history.add_user_message("Reply with just 'OK'.")
        settings = OpenAIChatPromptExecutionSettings(max_tokens=10, temperature=0.0)
        resp = await service.get_chat_message_content(chat_history=history, settings=settings)
        return str(resp)

    try:
        with console.status("Connecting to the LLM..."):
            answer = asyncio.run(_ping())
        console.print(f"[green]Connection successful.[/green] Response: {answer!r}")
    except Exception as exc:  # noqa: BLE001
        console.print(f"[red]LLM connection error:[/red] {exc}")
        raise typer.Exit(code=1)


@app.command()
def run(
    target: str = typer.Option("local", "--target", "-t", help="Target name from the configuration."),
    config: Optional[str] = typer.Option(None, "--config", "-c", help="Path to the configuration file."),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output directory."),
    only: Optional[str] = typer.Option(
        None, "--only", help="Run only specific collectors (comma-separated)."
    ),
    translate: Optional[str] = typer.Option(
        None,
        "--translate",
        "-T",
        help="Also produce translated reports, e.g. 'tr' or 'tr,de'. English is always produced.",
    ),
    json_export: bool = typer.Option(
        False, "--json", help="Also write a machine-readable JSON export of the collected data."
    ),
    no_raw: bool = typer.Option(False, "--no-raw", help="Do not include the raw-data appendix."),
    no_llm: bool = typer.Option(
        False, "--no-llm", help="Skip LLM analysis (collect data only)."
    ),
) -> None:
    """Run an assessment against a target and produce a Markdown report."""
    from healthcheck.engine import run_assessment

    cfg = _load_config(config)

    try:
        cfg.get_target(target)
    except KeyError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)

    selected = [s.strip() for s in only.split(",")] if only else None
    languages = [s.strip() for s in translate.split(",") if s.strip()] if translate else None

    translate_label = ",".join(languages) if languages else "none"
    console.print(
        Panel.fit(
            f"Target: [cyan]{target}[/cyan]\n"
            f"LLM: [cyan]{'off' if no_llm else cfg.llm.model_id}[/cyan]\n"
            f"Translate: [cyan]{translate_label}[/cyan]\n"
            f"Output: [cyan]{output or cfg.output_dir}[/cyan]",
            title="Starting assessment",
        )
    )

    def _progress(step: str) -> None:
        console.print(f"  [dim]->[/dim] {step}")

    try:
        out_paths = asyncio.run(
            run_assessment(
                cfg,
                target,
                output_dir=output,
                selected_collectors=selected,
                include_raw=not no_raw,
                use_llm=not no_llm,
                translate_to=languages,
                export_json=json_export,
                on_progress=_progress,
            )
        )
    except Exception as exc:  # noqa: BLE001
        console.print(f"[red]Assessment error:[/red] {exc}")
        raise typer.Exit(code=1)

    console.print("\n[green]Report(s) generated:[/green]")
    for path in out_paths:
        console.print(f"  - {path}")


if __name__ == "__main__":
    app()
