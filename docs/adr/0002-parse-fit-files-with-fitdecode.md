# Parse .FIT files with fitdecode

Resolves OD-003. We read uploaded .FIT files with `fitdecode`, which is MIT licensed, decodes as a stream and checks the file's CRC. The alternatives were:
- **Garmin's official `garmin-fit-sdk`:** current with every new device and message type. We turned it down because it ships under Garmin's FIT Protocol License Agreement rather than an open-source licence, and the project owner preferred an MIT dependency.
- **`fitparse`:** unmaintained since 2020.

The cost is that fitdecode's message profile can lag behind Garmin's newest devices. A field it does not know arrives unnamed, so a new device may lose a Metric until fitdecode catches up. Only `workouts/utils/fit_files.py` imports fitdecode, so moving to another parser means changing that one module.
