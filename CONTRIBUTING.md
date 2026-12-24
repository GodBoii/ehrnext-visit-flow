# Contributing to Visit Flow

Start with the command-line demo in the [README](README.md). A useful first exercise is to compute free intervals after a cancellation using only the public history. Include one adjacent pair of slots and demonstrate that a moved ticket occupies only its new interval.

Work on a branch from main. Run `python -m unittest discover -s tests -v` and `python -m ehrnext_flow`. Include the command, Python version and observed behavior in the pull request. For a rejected operation, test that the previous revision and the event count stay unchanged.

Keep the exercise offline and synthetic. No real schedules, exports, personal identifiers, organization names or screenshots of private systems. English and Persian feedback are welcome.
