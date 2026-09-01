"""Terminal rendering, kept separate from logic so it's easy to swap for a
web dashboard later without touching the advisor code."""
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from . import composition_analysis as comp
from .models import DraftState

console = Console()


def render_draft_state(state: DraftState, champions: dict):
    console.clear()
    console.rule("[bold cyan]LoL Draft Assistant[/bold cyan]")

    role_display = state.your_assigned_role or "unknown"
    console.print(f"Your role: [bold]{role_display}[/bold]   Phase: [bold]{state.phase}[/bold]")

    ally_profile = comp.build_profile(state.ally_picks, champions)
    enemy_profile = comp.build_profile(state.enemy_picks, champions)

    table = Table(box=box.SIMPLE)
    table.add_column("Your team")
    table.add_column("Enemy team")
    rows = max(len(state.ally_picks), len(state.enemy_picks), 1)
    for i in range(rows):
        left = state.ally_picks[i] if i < len(state.ally_picks) else ""
        right = state.enemy_picks[i] if i < len(state.enemy_picks) else "(hidden until locked)"
        table.add_row(left, right)
    console.print(table)

    if state.all_bans:
        console.print(f"[dim]Banned: {', '.join(state.all_bans)}[/dim]")

    for line in comp.summarize(ally_profile, "Your team"):
        console.print(f"[green]{line}[/green]")
    for line in comp.summarize(enemy_profile, "Enemy team"):
        console.print(f"[red]{line}[/red]")


def render_pick_suggestions(suggestions: list):
    console.print()
    console.print(Panel("[bold]It's your turn to pick - suggestions below[/bold]", style="yellow"))
    table = Table(box=box.SIMPLE_HEAVY)
    table.add_column("Champion", style="bold")
    table.add_column("Score", justify="right")
    table.add_column("Why")
    for s in suggestions:
        reason_text = "\n".join(f"- {r}" for r in s.reasons) or "-"
        table.add_row(s.champion, str(s.score), reason_text)
    console.print(table)


def render_build_advice(advice: dict):
    console.print()
    console.rule(f"[bold cyan]Build advice: {advice['champion']}[/bold cyan]")

    if advice["curated"]:
        b = advice["base_build"]
        console.print(f"[bold]Starting items:[/bold] {', '.join(b['starting_items'])}")
        console.print(f"[bold]Core build:[/bold] {' -> '.join(b['core_build'])}")
        boots = b.get("boots", {})
        console.print(f"[bold]Boots:[/bold] {boots.get('default', '-')} "
                       f"(swap if noted below)")
        console.print(f"[bold]Skill order:[/bold] {b['skill_order']}")
        runes = b.get("runes", {})
        console.print(f"[bold]Runes:[/bold] {runes.get('primary_tree')} ({runes.get('keystone')}) "
                       f"+ {', '.join(runes.get('primary_runes', []))} | "
                       f"Secondary: {runes.get('secondary_tree')} "
                       f"({', '.join(runes.get('secondary_runes', []))})")
        console.print(f"[bold]Summoner spells:[/bold] {', '.join(b.get('summoner_spells', []))}")
        if b.get("situational"):
            console.print("[bold]Baseline situational swaps:[/bold]")
            for s in b["situational"]:
                console.print(f"  - if {s['condition']}: {s['item']}")
    else:
        t = advice["generic_template"]
        console.print("[dim]No curated build for this champion yet - using a generic class template.[/dim]")
        console.print(f"[bold]Suggested build shape:[/bold] {' -> '.join(t['core_build'])}")
        console.print(f"[bold]Runes:[/bold] {t['runes']['primary_tree']} ({t['runes']['keystone']})")
        console.print(f"[bold]Skill order guidance:[/bold] {t['skill_order']}")

    if advice["situational_adjustments"]:
        console.print("\n[bold yellow]Adjustments for THIS game's enemy comp:[/bold yellow]")
        for note in advice["situational_adjustments"]:
            console.print(f"  * {note}")
