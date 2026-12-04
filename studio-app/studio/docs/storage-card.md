title: Storage and memory
What is loaded on this runtime and what is only on Drive.

- **Loaded video**: its files are on this runtime's disk. Opening and editing happen here, fast.
- **On Drive only (archived)**: the local copy was removed *after* Drive was checked. The video stays in your list with the same step counts. Opening it copies it back first.
- **Idle**: a loaded video you did not open or work on for the idle time (default 20 minutes). The idle card offers Extend or Archive.
- **AI models** (voice, speech check, aligner) use GPU memory. Unloading frees it; they load again the next time they are needed.
- Nothing is removed while a job runs, while a file is not on Drive yet, or while the video is open.
- Set the idle times and the policy (Manual, Ask, Auto) per kind here. Every automatic action is listed and appears in the bell.
