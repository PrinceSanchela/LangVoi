# Contributing to LangVoi

Thanks for taking the time to contribute.

## Development Setup

```bash
git clone https://github.com/PrinceSanchela/LangVoi.git
cd LangVoi
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

## Running Tests

Run the full test suite before opening a pull request:

```bash
python -m unittest discover -s tests -v
```

## Guidelines

- Keep `core/` modules decoupled from Tkinter so CLI and headless tests work without a display.
- Add unit tests in `tests/` for any new DSP, loader, exporter, or detector behavior.
- Use clear, scoped commit messages (e.g., `fix(audio): ...`, `feat(cli): ...`).
- Do not commit binaries (`.exe`, `.msix`, `.zip`), certificates (`.pfx`, `.cer`), or local config state.
