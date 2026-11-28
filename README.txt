TRACEBACK – Advanced Milestone 2 prototype
Python 3.10+; no third-party packages required.
Run python main.py (Windows: py main.py). Create two local accounts, register a lost item with one and a found item with the other. Match by lost ID, request a claim as the reporter, then log in as the finder to approve after real-world verification. Dashboard displays text bar charts.
Run python -m unittest -v test_project to reproduce automated tests. Run python demo.py to generate controlled scores without modifying live records.
CSV files and next_id.txt are created beside main.py. Do not upload real user data or password hashes to GitHub. This is a local single-process prototype, not a secure multi-user campus service. No actual university identity verification or staff role is implemented. Claim approval is by the finder, not campus security. CSV updates across multiple files are not transactional. Use a new folder; old milestone CSV has a different schema.
