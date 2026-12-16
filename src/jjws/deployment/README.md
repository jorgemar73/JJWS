# Deployment

Build and test the Linux executable on Linux and the Windows executable on Windows.
PyInstaller is not a general cross-compiler.

Checklist before the first packaged release:

- Pin dependency versions.
- Keep configuration (`.env`, data folder) **outside** the program files.
- Provide serial-port instructions (Linux `dialout` group; Windows COM port number).
- Back up the data folder before every upgrade; rehearse install, upgrade and rollback.
- Never bundle secrets or personal data.
