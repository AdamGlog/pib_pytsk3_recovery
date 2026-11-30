import pytsk3
import os
import time

# define recovery function with tracking variables
def recover_deleted_files(directory, fs_info, base_output_dir, current_rel_path="", current_depth=0, stats=None):
    # initialize stats dictionary on first call
    if stats is None:
        stats = {'fileCount': 0, 'folderCount': 0, 'recoveredVolume': 0, 'maxDepth': 0}

    # update maximum folder depth
    if current_depth > stats['maxDepth']:
        stats['maxDepth'] = current_depth

    # create current directory structure in output
    current_out_dir = os.path.join(base_output_dir, current_rel_path)
    if not os.path.exists(current_out_dir):
        os.makedirs(current_out_dir)

    for entry in directory:
        try:
            # check if entry has valid name attributes
            if not hasattr(entry.info, 'name') or not hasattr(entry.info.name, 'name'):
                continue
            
            # decode filename
            file_name = entry.info.name.name.decode('utf-8', errors="ignore")

            # skip current and parent directory markers
            if file_name in [".", ".."]:
                continue

            # process directory entries
            if entry.info.name.type == pytsk3.TSK_FS_NAME_TYPE_DIR:
                try: 
                    sub_dir = entry.as_directory()
                    
                    # increment folder count
                    stats['folderCount'] += 1
                    
                    # build relative path for structure preservation
                    next_rel_path = os.path.join(current_rel_path, file_name)
                    
                    # recursive call for subdirectories
                    recover_deleted_files(
                        sub_dir, fs_info, base_output_dir, 
                        next_rel_path, current_depth + 1, stats
                    )
                except Exception as e:
                    print(f"Could not open directory {file_name}: {e}")

            # process unallocated file entries
            elif entry.info.name.flags == pytsk3.TSK_FS_NAME_FLAG_UNALLOC:
                meta = entry.info.meta
                
                # verify metadata exists and belongs to regular file
                if not meta or meta.type != pytsk3.TSK_FS_META_TYPE_REG:
                    continue
                    
                file_size = meta.size
                inode = meta.addr
                
                try:
                    file_obj = fs_info.open_meta(inode=inode)
                    
                    # combine output path with clean filename
                    recovered_path = os.path.join(current_out_dir, file_name)
                    
                    # set parameters for chunk reading
                    offset = 0
                    chunk_size = 1024 * 1024 
                    
                    # write recovered data to output file
                    with open(recovered_path, "wb") as recovered_file:
                        while offset < file_size:
                            length = min(chunk_size, file_size - offset)
                            data = file_obj.read_random(offset, length)
                            if not data:
                                break
                            recovered_file.write(data)
                            offset += len(data)
                    
                    # restore original timestamps from metadata
                    try:
                        mtime = meta.mtime
                        atime = meta.atime
                        if mtime and atime:
                            os.utime(recovered_path, (atime, mtime))
                    except Exception:
                        pass
                            
                    # increment file count and volume size
                    stats['fileCount'] += 1
                    stats['recoveredVolume'] += file_size

                except Exception as e:
                    print(f"Failed to recover {file_name}: {e}")

        except Exception as e:
            print(f"Error processing entry: {e}")
            
    return stats


if __name__ == "__main__": 
    # set target device and path
    image_path = r"\\.\D:"
    # target_folder_path = "/test_folder/1easy_folder"
    # target_folder_path = "/test_folder/2medium_folder"
    target_folder_path = "/test_folder/3hard_folder"
    
    # setup output directory
    out_folder = "recovered_files"
    if not os.path.exists(out_folder):
        os.makedirs(out_folder)
        
    try:
        # initialize filesystem info
        image_handle = pytsk3.Img_Info(image_path)
        fs_info = pytsk3.FS_Info(image_handle)
        
        # open target directory
        target_dir = fs_info.open_dir(path=target_folder_path)
        
        # record start time
        start_time = time.time()
        start_time_str = time.strftime('%Y-%m-%d %H:%M:%S')
        
        print(f"Start: {start_time_str}")
        print(f"Scanning files in: D:{target_folder_path}")
        print("Recovering... (console output muted for speed)")
        
        # execute recovery process
        final_stats = recover_deleted_files(target_dir, fs_info, out_folder)
        
        # record end time
        end_time = time.time()
        end_time_str = time.strftime('%Y-%m-%d %H:%M:%S')
        duration = end_time - start_time
        
        # prevent division by zero for extremely fast operations
        if duration <= 0:
            duration = 0.001
            
        # calculate performance metrics
        files_per_sec = final_stats['fileCount'] / duration
        mb_per_sec = (final_stats['recoveredVolume'] / (1024 * 1024)) / duration
        gb_total = final_stats['recoveredVolume'] / (1024 * 1024 * 1024)
        
        # print final statistics
        print(f"\nEnd: {end_time_str}")
        print(f"Duration: {duration:.2f} seconds")
        print(f"Recovered files: {final_stats['fileCount']}")
        print(f"Recovered folders: {final_stats['folderCount']}")
        print(f"Folder depth: {final_stats['maxDepth']}")
        print(f"Total size: {final_stats['recoveredVolume']} bytes ({gb_total:.2f} GB)")
        print(f"Speed: {files_per_sec:.2f} files/s | {mb_per_sec:.2f} MB/s")
        
    except Exception as e:
        print("Failed to run recovery. Ensure terminal is Administrator mode and path exists:", str(e))