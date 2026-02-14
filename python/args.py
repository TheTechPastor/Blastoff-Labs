import click

@click.command()
@click.argument('input_file')
@click.argument('output_file')
@click.option('--verbose', is_flag=True, help='Enable verbose output')
def process(input_file, output_file, verbose):
    click.echo(f"Input: {input_file}")
    click.echo(f"Output: {output_file}")
    if verbose:
        click.echo("Verbose mode is on.")

if __name__ == "__main__":
    process()


