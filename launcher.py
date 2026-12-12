import customtkinter as ctk
from tkinter import messagebox
import minecraft_launcher_lib
import subprocess
import threading
import os
import json

# تنظیمات ظاهری
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class P350Launcher(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("P350 Launcher")
        self.geometry("500x550")
        
        self.minecraft_dir = minecraft_launcher_lib.utils.get_minecraft_directory()
        
        # --- تغییر مهم: ساخت پوشه مخصوص لانچر در AppData ویندوز ---
        # این کار باعث میشه فایل اکانت‌ها روی دسکتاپ کاربر ساخته نشه
        appdata_path = os.getenv('APPDATA') 
        self.launcher_dir = os.path.join(appdata_path, "P350Launcher")
        
        # اگر پوشه وجود نداشت، ساخته میشه
        if not os.path.exists(self.launcher_dir):
            os.makedirs(self.launcher_dir)
            
        self.accounts_file = os.path.join(self.launcher_dir, "accounts.json")
        self.accounts = self.load_accounts()
        
        # --- بخش اکانت‌ها ---
        ctk.CTkLabel(self, text="اکانت‌های شما:", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        
        account_frame = ctk.CTkFrame(self, fg_color="transparent")
        account_frame.pack(pady=5)
        
        # اگر اکانتی نبود، پیام مناسب نشون بده
        combo_values = self.accounts if self.accounts else ["اکانتی وجود ندارد"]
        self.account_combo = ctk.CTkComboBox(account_frame, width=200, values=combo_values)
        self.account_combo.pack(side="left", padx=5)
        
        self.add_acc_btn = ctk.CTkButton(account_frame, text="+ ساخت اکانت", width=80, command=self.add_account_dialog)
        self.add_acc_btn.pack(side="left", padx=5)
        
        # --- بخش انتخاب نسخه ---
        ctk.CTkLabel(self, text="انتخاب نسخه (Version):", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        self.version_combo = ctk.CTkComboBox(self, width=300, values=["در حال دریافت..."])
        self.version_combo.pack(pady=5)
        
        threading.Thread(target=self.load_versions, daemon=True).start()
        
        # --- دکمه شروع بازی ---
        self.play_button = ctk.CTkButton(self, text="شروع بازی (Play)", font=("Arial", 16, "bold"), 
                                         height=50, fg_color="#2FA572", hover_color="#1E7A4E", command=self.start_game_thread)
        self.play_button.pack(pady=30)
        
        # --- وضعیت ---
        self.status_label = ctk.CTkLabel(self, text="آماده", text_color="gray")
        self.status_label.pack(pady=10)

    def load_accounts(self):
        if os.path.exists(self.accounts_file):
            with open(self.accounts_file, "r") as f:
                return json.load(f)
        return []

    def save_accounts(self):
        with open(self.accounts_file, "w") as f:
            json.dump(self.accounts, f)

    def add_account_dialog(self):
        dialog = ctk.CTkInputDialog(text="نام اکانت جدید را وارد کنید:", title="ساخت اکانت")
        new_name = dialog.get_input()
        
        if new_name and new_name.strip():
            new_name = new_name.strip()
            if new_name not in self.accounts:
                self.accounts.append(new_name)
                self.save_accounts()
                self.account_combo.configure(values=self.accounts)
                self.account_combo.set(new_name)
                messagebox.showinfo("موفقیت", f"اکانت {new_name} ساخته شد!")
            else:
                messagebox.showwarning("توجه", "این نام قبلا ساخته شده است.")

    def load_versions(self):
        try:
            versions = minecraft_launcher_lib.utils.get_version_list()
            version_ids = [v["id"] for v in versions if v["type"] == "release"]
            self.version_combo.configure(values=version_ids)
            self.version_combo.set(version_ids[0]) 
        except Exception as e:
            self.status_label.configure(text=f"خطا در دریافت نسخه‌ها: {e}")

    def start_game_thread(self):
        selected_account = self.account_combo.get()
        if selected_account == "اکانتی وجود ندارد" or not selected_account:
            messagebox.showwarning("خطا", "لطفاً ابتدا یک اکانت بسازید.")
            return
            
        self.play_button.configure(state="disabled", text="در حال آماده‌سازی...")
        threading.Thread(target=self.launch_game, args=(selected_account,), daemon=True).start()

    def launch_game(self, username):
        version = self.version_combo.get()

        self.status_label.configure(text=f"در حال بررسی نسخه {version}...")

        try:
            minecraft_launcher_lib.install.install_minecraft_version(version, self.minecraft_dir)
            self.status_label.configure(text="دانلود/بررسی کامل شد. در حال اجرا...")

            options = {
                "username": username,
                "uuid": "", 
                "token": "0"
            }

            command = minecraft_launcher_lib.command.get_minecraft_command(version, self.minecraft_dir, options)
            subprocess.Popen(command, cwd=self.minecraft_dir)
            
            self.status_label.configure(text=f"بازی با اکانت {username} اجرا شد!")
            
        except Exception as e:
            messagebox.showerror("خطا در اجرا", f"مشکلی پیش آمد:\n{e}")
            self.status_label.configure(text="خطا در اجرا")
        
        finally:
            self.play_button.configure(state="normal", text="شروع بازی (Play)")

if __name__ == "__main__":
    app = P350Launcher()
    app.mainloop()
