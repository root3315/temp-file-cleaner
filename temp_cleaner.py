#!/usr/bin/env python3
"""
Temp File Cleaner - Quick script to clean up temp files and free disk space.
Scans common temp directories and removes old/unnecessary files.
"""

import os
import sys
import argparse
import shutil
from pathlib import Path
from datetime import datetime, timedelta


def get_temp_directories():
    """Return a list of common temp directories to scan."""
    temp_dirs = []
    
    if os.name == 'nt':
        temp_env = os.environ.get('TEMP', '')
        tmp_env = os.environ.get('TMP', '')
        if temp_env and os.path.isdir(temp_env):
            temp_dirs.append(temp_env)
        if tmp_env and os.path.isdir(tmp_env) and tmp_env != temp_env:
            temp_dirs.append(tmp_env)
        temp_dirs.append(r'C:\Windows\Temp')
    else:
        temp_dirs.extend([
            '/tmp',
            '/var/tmp',
            os.path.expanduser('~/.cache'),
        ])
    
    return [d for d in temp_dirs if os.path.isdir(d)]


def get_file_age_days(filepath):
    """Get the age of a file in days based on modification time."""
    try:
        mtime = os.path.getmtime(filepath)
        age = datetime.now() - datetime.fromtimestamp(mtime)
        return age.days
    except (OSError, ValueError):
        return 0


def get_file_size(filepath):
    """Get file size in bytes, return 0 if inaccessible."""
    try:
        return os.path.getsize(filepath)
    except OSError:
        return 0


def is_safe_to_remove(filepath, dry_run=False):
    """Check if a file is safe to remove based on common patterns."""
    safe_extensions = {
        '.tmp', '.temp', '.cache', '.log', '.old', '.bak',
        '.swp', '.swo', '.pyc', '.pyo', '.o', '.obj',
        '.dmp', '.crash', '.core', '.pid',
    }
    
    safe_patterns = {
        'tmp', 'temp', 'cache', 'log', 'backup',
        'old', 'bak', 'swp', 'pyc',
    }
    
    path_lower = filepath.lower()
    name = os.path.basename(path_lower)
    ext = os.path.splitext(path_lower)[1]
    
    if ext in safe_extensions:
        return True
    
    for pattern in safe_patterns:
        if pattern in name:
            return True
    
    return False


def scan_directory(directory, max_age_days, min_size_bytes, dry_run=False):
    """
    Scan a directory for removable temp files.
    Returns tuple of (files_to_remove, total_size, errors).
    """
    files_to_remove = []
    total_size = 0
    errors = []
    
    try:
        for root, dirs, files in os.walk(directory, topdown=True):
            dirs_to_remove = []
            
            for dirname in dirs:
                dir_path = os.path.join(root, dirname)
                if dirname.lower() in {'cache', 'tmp', 'temp'}:
                    try:
                        dir_age = get_file_age_days(dir_path)
                        if dir_age > max_age_days:
                            dirs_to_remove.append(dirname)
                    except (OSError, ValueError):
                        pass
            
            for filename in files:
                filepath = os.path.join(root, filename)
                
                try:
                    if not os.path.isfile(filepath):
                        continue
                    
                    file_age = get_file_age_days(filepath)
                    file_size = get_file_size(filepath)
                    
                    if file_age < max_age_days and file_size < min_size_bytes:
                        continue
                    
                    if is_safe_to_remove(filepath, dry_run):
                        files_to_remove.append(filepath)
                        total_size += file_size
                    elif file_age > max_age_days * 2:
                        files_to_remove.append(filepath)
                        total_size += file_size
                        
                except OSError as e:
                    errors.append((filepath, str(e)))
            
            for dirname in dirs_to_remove:
                dir_path = os.path.join(root, dirname)
                try:
                    dir_size = sum(
                        get_file_size(os.path.join(r, f))
                        for r, _, fs in os.walk(dir_path)
                        for f in fs
                    )
                    files_to_remove.append(('DIR', dir_path, dir_size))
                    total_size += dir_size
                except OSError as e:
                    errors.append((dir_path, str(e)))
                    
    except PermissionError as e:
        errors.append((directory, f'Permission denied: {e}'))
    except OSError as e:
        errors.append((directory, str(e)))
    
    return files_to_remove, total_size, errors


def format_size(size_bytes):
    """Format bytes into human-readable size."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f'{size_bytes:.2f} {unit}'
        size_bytes /= 1024
    return f'{size_bytes:.2f} PB'


def remove_files(files_info, dry_run=False, verbose=False):
    """Remove files and directories from the list."""
    removed_count = 0
    removed_size = 0
    failed_count = 0
    
    for item in files_info:
        if isinstance(item, tuple) and item[0] == 'DIR':
            _, filepath, size = item
            if dry_run:
                if verbose:
                    print(f'  [DRY] Would remove directory: {filepath}')
                removed_count += 1
                removed_size += size
            else:
                try:
                    shutil.rmtree(filepath)
                    removed_count += 1
                    removed_size += size
                    if verbose:
                        print(f'  Removed directory: {filepath}')
                except OSError as e:
                    failed_count += 1
                    if verbose:
                        print(f'  Failed to remove directory {filepath}: {e}')
        else:
            filepath = item
            size = get_file_size(filepath)
            if dry_run:
                if verbose:
                    print(f'  [DRY] Would remove: {filepath}')
                removed_count += 1
                removed_size += size
            else:
                try:
                    os.remove(filepath)
                    removed_count += 1
                    removed_size += size
                    if verbose:
                        print(f'  Removed: {filepath}')
                except OSError as e:
                    failed_count += 1
                    if verbose:
                        print(f'  Failed to remove {filepath}: {e}')
    
    return removed_count, removed_size, failed_count


def main():
    parser = argparse.ArgumentParser(
        description='Clean up temp files and free disk space',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  %(prog)s                      Scan and remove temp files
  %(prog)s --dry-run            Show what would be removed
  %(prog)s --age 7              Only remove files older than 7 days
  %(prog)s --verbose            Show detailed output
        '''
    )
    
    parser.add_argument(
        '--dry-run', '-n',
        action='store_true',
        help='Show what would be removed without actually removing'
    )
    parser.add_argument(
        '--age', '-a',
        type=int,
        default=3,
        help='Minimum file age in days (default: 3)'
    )
    parser.add_argument(
        '--min-size', '-s',
        type=int,
        default=1024,
        help='Minimum file size in bytes to consider (default: 1024)'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Show detailed output'
    )
    parser.add_argument(
        '--dirs', '-d',
        nargs='+',
        help='Specific directories to scan (default: system temp dirs)'
    )
    
    args = parser.parse_args()
    
    if args.dirs:
        scan_dirs = [d for d in args.dirs if os.path.isdir(d)]
        if not scan_dirs:
            print('No valid directories specified.')
            sys.exit(1)
    else:
        scan_dirs = get_temp_directories()
    
    if not scan_dirs:
        print('No temp directories found to scan.')
        sys.exit(1)
    
    print(f'Scanning {len(scan_dirs)} directory(ies) for temp files...')
    print(f'Criteria: files older than {args.age} days or larger than {args.min_size} bytes')
    if args.dry_run:
        print('*** DRY RUN - No files will be removed ***')
    print()
    
    all_files = []
    total_size = 0
    all_errors = []
    
    for directory in scan_dirs:
        if args.verbose:
            print(f'Scanning: {directory}')
        
        files, size, errors = scan_directory(
            directory,
            args.age,
            args.min_size,
            args.dry_run
        )
        
        all_files.extend(files)
        total_size += size
        all_errors.extend(errors)
    
    if not all_files:
        print('No temp files found matching the criteria.')
        return
    
    print(f'Found {len(all_files)} file(s)/directory(ies) to remove')
    print(f'Total size: {format_size(total_size)}')
    print()
    
    if args.dry_run:
        print('Files that would be removed:')
    else:
        print('Removing files...')
    
    removed, freed, failed = remove_files(all_files, args.dry_run, args.verbose)
    
    print()
    print('=' * 50)
    if args.dry_run:
        print(f'Dry run complete. Would remove {removed} items.')
        print(f'Would free: {format_size(freed)}')
    else:
        print(f'Cleanup complete. Removed {removed} items.')
        print(f'Freed: {format_size(freed)}')
        if failed > 0:
            print(f'Failed to remove {failed} items (may require elevated permissions)')
    
    if all_errors and args.verbose:
        print()
        print('Errors encountered:')
        for path, error in all_errors[:10]:
            print(f'  {path}: {error}')
        if len(all_errors) > 10:
            print(f'  ... and {len(all_errors) - 10} more errors')


if __name__ == '__main__':
    main()
