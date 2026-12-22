"""Run without arguments for the GUI, or use CLI commands for automation."""
import argparse
import os
import sys
import time
from pathlib import Path
from backup_core import BASE, LocalStore, S3Store, backup, history, restore, DEFAULT_STORE


def make_store(mode, bucket, region, local_folder):
    return S3Store(bucket, region) if mode == "s3" else LocalStore(local_folder)


def cli():
    parser = argparse.ArgumentParser(description="Automated Cloud Backup System")
    parser.add_argument("--mode", choices=["local", "s3"], default="local")
    parser.add_argument("--bucket", default=os.environ.get("BACKUP_BUCKET", ""))
    parser.add_argument("--region", default=os.environ.get("AWS_DEFAULT_REGION", ""))
    parser.add_argument("--local-folder", default=str(DEFAULT_STORE))
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("backup", help="Create a backup")
    p.add_argument("source")
    sub.add_parser("history", help="List all completed backups")
    p = sub.add_parser("restore", help="Restore a selected backup")
    p.add_argument("key")
    p.add_argument("destination")
    p = sub.add_parser("schedule", help="Back up immediately, then repeat while this process is open")
    p.add_argument("source")
    p.add_argument("--minutes", type=float, default=60)
    args = parser.parse_args()
    try:
        store = make_store(args.mode, args.bucket, args.region, args.local_folder)
        if args.command == "backup":
            print("SUCCESS:", backup(args.source, store))
        elif args.command == "history":
            rows = history(store)
            if not rows:
                print("No backups yet.")
            for row in rows:
                print(f"{row['key']} | {row['size']:,} bytes | {row['updated']}")
        elif args.command == "restore":
            print("RESTORED:", restore(store, args.key, args.destination))
        else:
            if args.minutes < 0.1:
                raise ValueError("Interval must be at least 0.1 minutes.")
            print("Automatic backup running. Press Ctrl+C to stop.", flush=True)
            while True:
                try:
                    print("SUCCESS:", backup(args.source, store), flush=True)
                except Exception as exc:
                    print("Backup failed:", exc, file=sys.stderr, flush=True)
                time.sleep(args.minutes * 60)
    except KeyboardInterrupt:
        print("\nAutomation stopped.")
    except Exception as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1
    return 0


def gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    root = tk.Tk()
    root.title("CloudVault | Automated Cloud Backup System")
    root.geometry("970x660")
    root.minsize(800, 600)
    root.configure(background="#e9eff5")
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TFrame", background="#e9eff5")
    style.configure("TLabel", background="#e9eff5", foreground="#142d45", font=("Segoe UI", 10))
    style.configure("TButton", font=("Segoe UI", 10), padding=8)
    style.configure("Treeview", rowheight=30, font=("Segoe UI", 10))
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    header = tk.Frame(root, background="#15334b", padx=24, pady=16)
    header.pack(fill="x")
    tk.Label(header, text="CLOUDVAULT  /  AUTOMATED CLOUD BACKUP", fg="white",
             bg="#15334b", font=("Segoe UI", 17, "bold")).pack(anchor="w")
    tk.Label(header, text="Back up local files to Amazon S3, or use the offline demonstration.",
             fg="#c9e4f7", bg="#15334b", font=("Segoe UI", 10)).pack(anchor="w", pady=(4, 0))
    body = ttk.Frame(root, padding=18)
    body.pack(fill="both", expand=True)
    mode = tk.StringVar(value="s3" if os.getenv("BACKUP_MODE") == "s3" else "local")
    bucket = tk.StringVar(value=os.getenv("BACKUP_BUCKET", ""))
    region = tk.StringVar(value=os.getenv("AWS_DEFAULT_REGION", "ap-south-1"))
    folder = tk.StringVar(value=str(BASE / "sample_files"))
    destination = tk.StringVar(value=str(BASE / "restores"))
    interval = tk.StringVar(value="1")
    status = tk.StringVar(value="Ready. Select Backup Now for the offline demo.")
    auto = {"job": None, "settings": None}
    settings = ttk.Frame(body)
    settings.pack(fill="x")
    settings.columnconfigure(1, weight=1)
    ttk.Label(settings, text="Storage mode").grid(row=0, column=0, sticky="w", pady=5)
    ttk.Combobox(settings, textvariable=mode, values=["local", "s3"], state="readonly", width=14).grid(row=0, column=1, sticky="w")
    ttk.Label(settings, text="AWS bucket (S3 only)").grid(row=1, column=0, sticky="w", pady=5)
    ttk.Entry(settings, textvariable=bucket).grid(row=1, column=1, sticky="ew", padx=8)
    ttk.Label(settings, text="Region").grid(row=1, column=2, sticky="e")
    ttk.Entry(settings, textvariable=region, width=15).grid(row=1, column=3, sticky="ew", padx=8)

    def browse(var):
        chosen = filedialog.askdirectory()
        if chosen:
            var.set(chosen)

    for row, label, var in [(2, "Source folder", folder), (3, "Restore location", destination)]:
        ttk.Label(settings, text=label).grid(row=row, column=0, sticky="w", pady=5)
        ttk.Entry(settings, textvariable=var).grid(row=row, column=1, columnspan=2, sticky="ew", padx=8)
        ttk.Button(settings, text="Browse", command=lambda v=var: browse(v)).grid(row=row, column=3, sticky="ew")

    def store():
        return make_store(mode.get(), bucket.get(), region.get(), DEFAULT_STORE)

    tree = ttk.Treeview(body, columns=("key", "size", "created"), show="headings", selectmode="browse", height=7)
    for col, heading, width in [("key", "Backup object", 520), ("size", "Size (bytes)", 120), ("created", "UTC timestamp", 190)]:
        tree.heading(col, text=heading)
        tree.column(col, width=width, minwidth=90)
    record_map = {}

    def refresh():
        try:
            rows = history(store())
            tree.delete(*tree.get_children())
            record_map.clear()
            for idx, row in enumerate(rows):
                item = str(idx)
                record_map[item] = row["key"]
                tree.insert("", "end", iid=item, values=(row["key"], f"{row['size']:,}", str(row["updated"])[:19]))
            count_label.configure(text=f"{len(rows)} backup(s)  •  {mode.get().upper()}")
            status.set("History refreshed.")
        except Exception as exc:
            status.set(f"Error: {exc}")
            messagebox.showerror("History error", str(exc))

    def run_backup():
        try:
            result = backup(folder.get(), store())
            refresh()
            status.set(f"Backup successful: {result['files']} file(s), {result['size']:,} bytes.")
        except Exception as exc:
            status.set(f"Backup failed: {exc}")
            messagebox.showerror("Backup failed", str(exc))

    def run_restore():
        selection = tree.selection()
        if not selection:
            messagebox.showinfo("Restore", "Select a backup from the history table first.")
            return
        try:
            result = restore(store(), record_map[selection[0]], destination.get())
            status.set(f"Restored {result['files']} file(s).")
            messagebox.showinfo("Restore successful", f"Files restored in:\n{result['folder']}")
        except Exception as exc:
            status.set(f"Restore failed: {exc}")
            messagebox.showerror("Restore failed", str(exc))

    def stop_auto():
        if auto["job"] is not None:
            root.after_cancel(auto["job"])
        auto["job"] = None
        auto["settings"] = None
        status.set("Automatic backup stopped.")

    def tick():
        if auto["settings"] is None:
            return
        try:
            source, target, milliseconds = auto["settings"]
            result = backup(source, target)
            refresh()
            status.set(f"Auto backup successful: {result['files']} file(s). Next run in {milliseconds / 60000:g} min.")
            auto["job"] = root.after(milliseconds, tick)
        except Exception as exc:
            auto["job"] = None
            auto["settings"] = None
            status.set(f"Auto backup stopped: {exc}")
            messagebox.showerror("Auto backup failed", str(exc))

    def start_auto():
        try:
            minutes = float(interval.get())
            if not 0.1 <= minutes <= 1440:
                raise ValueError("Enter an interval from 0.1 to 1440 minutes.")
            if auto["settings"] is not None:
                stop_auto()
            auto["settings"] = (folder.get(), store(), int(minutes * 60000))
            tick()
        except Exception as exc:
            messagebox.showerror("Automation error", str(exc))

    buttons = ttk.Frame(body)
    buttons.pack(fill="x", pady=10)
    for label, action in [("Backup Now", run_backup), ("Refresh History", refresh), ("Restore Selected", run_restore)]:
        ttk.Button(buttons, text=label, command=action).pack(side="left", padx=(0, 8))
    count_label = ttk.Label(buttons, text="0 backups")
    count_label.pack(side="right")
    tree.pack(fill="both", expand=True)
    auto_row = ttk.Frame(body)
    auto_row.pack(fill="x", pady=(12, 0))
    ttk.Label(auto_row, text="Auto backup every (minutes)").pack(side="left")
    ttk.Entry(auto_row, textvariable=interval, width=6).pack(side="left", padx=8)
    ttk.Button(auto_row, text="Start Auto Backup", command=start_auto).pack(side="left", padx=4)
    ttk.Button(auto_row, text="Stop", command=stop_auto).pack(side="left", padx=4)
    ttk.Label(body, textvariable=status, wraplength=880).pack(anchor="w", pady=(12, 0))
    def mode_changed(*_):
        if auto["settings"] is not None:
            stop_auto()
        tree.delete(*tree.get_children())
        record_map.clear()
        count_label.configure(text="Refresh history")
        status.set("Storage changed. Click Refresh History.")
    mode.trace_add("write", mode_changed)
    bucket.trace_add("write", mode_changed)
    region.trace_add("write", mode_changed)
    refresh()
    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        gui()
    else:
        sys.exit(cli())
