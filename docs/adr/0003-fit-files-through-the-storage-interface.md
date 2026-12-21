# Original .FIT files go only through a private Django storage

OD-002 (hosting and file storage) stays open. What is decided:
- **Where files go:** original .FIT files are written and read only through the `fit_files` entry in Django's `STORAGES`. For now it is local disk under `FIT_FILES_ROOT`, outside any served path, with no `base_url`, so a file has no URL.
- **How the owner gets one:** only through an authenticated view that checks ownership (NFR-SEC-006). That view streams the file through Django, never by redirecting to the storage.
- **Naming:** files are named by upload date and a random token, never by the User's file name.

Because no code touches the filesystem directly, OD-002 can later choose another backend by changing that one settings entry, for example a private S3-compatible bucket through `django-storages`. Whatever backend is chosen must keep the files private. The cost of streaming through Django is that downloads use an application worker. That is acceptable at launch scale (NFR-PERF-003).
