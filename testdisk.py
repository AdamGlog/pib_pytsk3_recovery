import os
import time

# define analyze function for folder statistics
def analyze_folder(target_dir):
    stats = {'fileCount': 0, 'folderCount': 0, 'recoveredVolume': 0, 'maxDepth': 0}
    if not os.path.exists(target_dir):
        return stats
    base_depth = os.path.abspath(target_dir).rstrip(os.sep).count(os.sep)
    for root, dirs, files in os.walk(target_dir):
        current_depth = os.path.abspath(root).rstrip(os.sep).count(os.sep) - base_depth
        if current_depth > stats['maxDepth']:
            stats['maxDepth'] = current_depth
        stats['folderCount'] += len(dirs)
        stats['fileCount'] += len(files)
        for file in files:
            file_path = os.path.join(root, file)
            try:
                stats['recoveredVolume'] += os.path.getsize(file_path)
            except OSError:
                pass
    return stats


if __name__ == "__main__":
    out_folder = "recovered_files"
    out_folder_abs = os.path.abspath(out_folder)

    print("waiting for testdisk file copy to begin in 'recovered_files'...")

    # wait for target directory creation and first recovered file
    while not os.path.exists(out_folder_abs) or sum(len(f) for _, _, f in os.walk(out_folder_abs)) == 0:
        time.sleep(0.2)

    # record start timestamp when copy operation starts
    start_time = time.time()
    start_time_str = time.strftime('%Y-%m-%d %H:%M:%S')
    print(f"Start detected: {start_time_str}")
    print("Monitoring file recovery progress...")

    # track folder volume growth until write operations stop
    last_size = 0
    stable_seconds = 0
    idle_threshold = 4

    while True:
        current_size = sum(
            os.path.getsize(os.path.join(r, f))
            for r, _, files in os.walk(out_folder_abs)
            for f in files
        )

        if current_size == last_size and current_size > 0:
            stable_seconds += 1
            if stable_seconds >= idle_threshold:
                break
        else:
            stable_seconds = 0
            last_size = current_size

        time.sleep(1)

    # calculate duration excluding idle detection window
    end_time = time.time() - idle_threshold
    end_time_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(end_time))
    duration = end_time - start_time

    if duration <= 0:
        duration = 0.001

    # collect final metrics
    final_stats = analyze_folder(out_folder_abs)
    files_per_sec = final_stats['fileCount'] / duration
    mb_per_sec = (final_stats['recoveredVolume'] / (1024 * 1024)) / duration
    gb_total = final_stats['recoveredVolume'] / (1024 * 1024 * 1024)

    # print benchmark results
    print(f"\nEnd: {end_time_str}")
    print(f"Duration: {duration:.2f} seconds")
    print(f"Recovered files: {final_stats['fileCount']}")
    print(f"Recovered folders: {final_stats['folderCount']}")
    print(f"Folder depth: {final_stats['maxDepth']}")
    print(f"Total size: {final_stats['recoveredVolume']} bytes ({gb_total:.2f} GB)")
    print(f"Speed: {files_per_sec:.2f} files/s | {mb_per_sec:.2f} MB/s")