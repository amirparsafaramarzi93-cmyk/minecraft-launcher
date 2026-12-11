import customtkinter as ctk
from tkinter import messagebox
import minecraft_launcher_lib
import subprocess
import threading
import os

# تنظیمات ظاهری
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class TLauncherStyle(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("My Minecraft Launcher")
        self.geometry("500x400")
        
        # مسیر پوشه ماینکرفت
        self.minecraft_dir = minecraft_launcher_lib.utils.get_minecraft_directory()
        
        # --- بخش نام کاربری ---
        ctk.CTkLabel(self, text="نام کاربری (Username):", font=("Arial", 14)).pack(pady=(20, 5))
        self.username_entry = ctk.CTkEntry(self, width=300, placeholder_text="نام دلخواه خود را وارد کنید")
        self.username_entry.pack(pady=5)
        
        # --- بخش انتخاب نسخه ---
        ctk.CTkLabel(self, text="انتخاب نسخه (Version):", font=("Arial", 14)).pack(pady=(15, 5))
        self.version_combo = ctk.CTkComboBox(self, width=300, values=["در حال دریافت..."])
        self.version_combo.pack(pady=5)
        
        # دریافت لیست نسخه‌ها در پس‌زمینه (تا برنامه هنگ نکند)
        threading.Thread(target=self.load_versions, daemon=True).start()
        
        # --- دکمه شروع بازی ---
        self.play_button = ctk.CTkButton(self, text="شروع بازی (Play)", font=("Arial", 16, "bold"), 
                                         height=50, command=self.start_game_thread)
        self.play_button.pack(pady=30)
        
        # --- وضعیت ---
        self.status_label = ctk.CTkLabel(self, text="آماده", text_color="gray")
        self.status_label.pack(pady=10)

    def load_versions(self):
        try:
            # دریافت لیست نسخه‌های رسمی ماینکرفت
            versions = minecraft_launcher_lib.utils.get_version_list()
            version_ids = [v["id"] for v in versions if v["type"] == "release"]
            self.version_combo.configure(values=version_ids)
            self.version_combo.set(version_ids[0]) # انتخاب اولین نسخه به صورت پیش‌فرض
        except Exception as e:
            self.status_label.configure(text=f"خطا در دریافت نسخه‌ها: {e}")

    def start_game_thread(self):
        # اجرای بازی در یک ترد جداگانه تا رابط کاربری قفل نکند
        self.play_button.configure(state="disabled", text="در حال آماده‌سازی...")
        threading.Thread(target=self.launch_game, daemon=True).start()

    def launch_game(self):
        username = self.username_entry.get().strip()
        version = self.version_combo.get()

        if not username:
            messagebox.showwarning("خطا", "لطفاً یک نام کاربری وارد کنید.")
            self.play_button.configure(state="normal", text="شروع بازی (Play)")
            return

        self.status_label.configure(text=f"در حال بررسی نسخه {version}...")

        try:
            # ۱. دانلود و نصب نسخه (اگر نصب نباشد)
            # این تابع خودش فایل‌های مورد نیاز را از سرورهای Mojang دانلود می‌کند
            minecraft_launcher_lib.install.install_minecraft_version(version, self.minecraft_dir)
            
            self.status_label.configure(text="دانلود کامل شد. در حال اجرا...")

            # ۲. تنظیمات اجرای آفلاین (شبیه TLauncher)
            options = {
                "username": username,
                "uuid": "", # کتابخانه خودش یک UUID آفلاین می‌سازد
                "token": "0" # توکن ساختگی برای حالت آفلاین
            }

            # ۳. ساخت دستور اجرا
            command = minecraft_launcher_lib.command.get_minecraft_command(version, self.minecraft_dir, options)

            # ۴. اجرای بازی
            subprocess.Popen(command, cwd=self.minecraft_dir)
            
            self.status_label.configure(text="بازی با موفقیت اجرا شد!")
            
        except Exception as e:
            messagebox.showerror("خطا در اجرا", f"مشکلی پیش آمد:\n{e}")
            self.status_label.configure(text="خطا در اجرا")
        
        finally:
            self.play_button.configure(state="normal", text="شروع بازی (Play)")

if __name__ == "__main__":
    app = TLauncherStyle()
    app.mainloop()
