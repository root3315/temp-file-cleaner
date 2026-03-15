# Temp File Cleaner

Quick script to clean up temp files and free disk space. Because sometimes your disk is full and you just need to reclaim some space without thinking too hard.

## What it does

Scans common temp directories and removes files that are:
- Old (default: 3+ days)
- Large enough to matter (default: 1KB+)
- Match common temp file patterns (`.tmp`, `.cache`, `.log`, `.bak`, etc.)

It also identifies and removes entire cache/temp directories that haven't been touched in a while.

## Quick start

```bash
python temp_cleaner.py
```

That's it. It'll scan your system temp dirs and clean things up.

## Options

```
--dry-run, -n     Show what would be removed without actually doing it
--age, -a         Minimum file age in days (default: 3)
--min-size, -s    Minimum file size in bytes (default: 1024)
--verbose, -v     Show each file as it's removed
--dirs, -d        Specify custom directories to scan
```

## Examples

See what would get removed before pulling the trigger:
```bash
python temp_cleaner.py --dry-run --verbose
```

Only clean up really old stuff (30+ days):
```bash
python temp_cleaner.py --age 30
```

Clean a specific directory:
```bash
python temp_cleaner.py --dirs /path/to/messy/folder
```

Full verbose cleanup:
```bash
python temp_cleaner.py --verbose
```

## How it decides what's safe

The script uses a few heuristics:
- File extensions like `.tmp`, `.temp`, `.cache`, `.log`, `.bak`, `.swp`, `.pyc`
- Filename patterns containing words like `tmp`, `temp`, `cache`, `log`, `backup`
- Files older than 2x the age threshold (even if they don't match patterns)

It won't touch anything that doesn't match these criteria unless the file is really old.

## Directories it scans

**Linux/Mac:**
- `/tmp`
- `/var/tmp`
- `~/.cache`

**Windows:**
- `%TEMP%`
- `%TMP%`
- `C:\Windows\Temp`

## Notes

- You might need sudo/admin privileges for some system temp dirs
- The script is conservative by default - adjust `--age` if you want it more aggressive
- Always run with `--dry-run` first if you're unsure what'll happen

## License

Do whatever you want with it.
