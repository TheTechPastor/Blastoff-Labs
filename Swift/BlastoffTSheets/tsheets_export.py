import click
import json
import pandas as pd

@click.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.argument("output_file", type=click.Path(writable=True))
@click.option("--verbose", is_flag=True, help="Enable verbose output")
def export_tsheets(input_file, output_file, verbose):
    """Export TSheets JSON data to an Excel file."""
    
    if verbose:
        click.echo(f"Reading input: {input_file}")

    # Load JSON data
    with open(input_file, 'r') as f:
        data = json.load(f)

    # You may need to adapt this based on actual structure
    time_entries = data.get('results', {}).get('timesheets', {}).values()
    if not time_entries:
        click.echo("No timesheet data found.")
        return

    if verbose:
        click.echo(f"Found {len(time_entries)} time entries")

    # Convert to DataFrame
    df = pd.DataFrame(time_entries)

    # Optional: select and rename columns
    if verbose:
        click.echo("Cleaning data...")
    df = df[["user_id", "date", "start", "end", "duration"]]
    df["duration_hours"] = df["duration"] / 3600

    # Save to Excel
    df.to_excel(output_file, index=False)

    click.secho(f"Export complete: {output_file}", fg="green")

if __name__ == "__main__":
    export_tsheets()
