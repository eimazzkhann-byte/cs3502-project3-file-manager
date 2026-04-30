# CS 3502 Project 3 - File System Implementation

This project is a Python Tkinter file manager built for CS 3502 Operating Systems Project 3.
It demonstrates CRUD file operations, directory navigation, metadata display, and OS-aware error handling.

## Platform Tested On
Ubuntu running inside Oracle VirtualBox on Windows 11

## Dependencies
- Python 3.10+
- Tkinter (usually included with Python on Ubuntu)

## Files
- `main.py` - GUI layer and app flow
- `fileops.py` - file system operations layer and OS error mapping
- `demo_setup.py` - helper script that builds a demo workspace with sample files and edge cases

## Run
```bash
python3 main.py
```

## Optional Demo Workspace Setup
```bash
python3 demo_setup.py
```

## Features
- Create files and directories
- Read and view file contents
- Update and save file contents
- Delete files and directories with confirmation
- Rename files and directories
- Navigate directories
- Copy and move files or folders
- Display metadata such as size, timestamps, and permissions
- Graceful error handling for common OS-level issues
