import argparse

parser = argparse.ArgumentParser(description="Process some files.")
parser.add_argument("input_file", help="Input file path")
parser.add_argument("output_file", help="Output file path")
parser.add_argument("--verbose", action="store_true", help="Enable verbose output")

args = parser.parse_args()

print(f"Input: {args.input_file}")
print(f"Output: {args.output_file}")
if args.verbose:
    print("Verbose mode is on.")
