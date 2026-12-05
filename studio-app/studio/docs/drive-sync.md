title: Drive copy
Work happens on this runtime's disk. A background copy sends each file to Drive as soon as it is made, and checks the size of what arrived.

- The list of files still to copy is saved on disk, so it survives a restart of the app. After a restart or reconnect the app compares your files with Drive and queues any that differ.
- **N files not on Drive yet** shows in the connection chip and here. Keep the notebook running until it is 0.
- If Drive is slow, full or over its daily limit, the files stay queued and retry; nothing is lost on this runtime.
- Without a Drive folder (local run) nothing is copied and archiving is off.
