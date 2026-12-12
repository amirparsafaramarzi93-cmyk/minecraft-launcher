import customtkinter as ctk
from tkinter import messagebox, filedialog
import minecraft_launcher_lib
import subprocess
import threading
import os
import json
import sys
import shutil
from PIL import Image

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class P350Launcher(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("P350 Launcher")
        self.geometry("600x700")
        
        bg_image_path = resource_path("bg.png")
        if os.path.exists(bg_image_path):
            self.bg_image = ctk.CTkImage(Image.open(bg_image_path), size=(600, 700))
            self.bg_label = ctk.CTkLabel(self, image=self.bg_image, text="")
            self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        
        self.minecraft_dir = minecraft_launcher_lib.utils.get_minecraft_directory()
        
        appdata_path = os.getenv('APPDATA') 
        self.launcher_dir = os.path.join(appdata_path, "P350Launcher")
        if not os.path.exists(self.launcher_dir):
            os.makedirs(self.launcher_dir)
            
        self.accounts_file = os.path.join(self.launcher_dir, "accounts.json")
        self.settings_file = os.path.join(self.launcher_dir, "settings.json")
        
        self.accounts = self.load_accounts()
        self.settings = self.load_settings()
        
        self.main_frame = ctk.CTkFrame(self, fg_color="black", bg_color="transparent", corner_radius=15)
        self.main_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        # --- بخش اکانت‌ها ---
        ctk.CTkLabel(self.main_frame, text="اکانت‌های شما:", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        account_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        account_frame.pack(pady=5)
        
        combo_values = self.accounts if self.accounts else ["اکانتی وجود ندارد"]
        self.account_combo = ctk.CTkComboBox(account_frame, width=200, values=combo_values)
        self.account_combo.pack(side="left", padx=5)
        
        if self.settings.get("last_account") in self.accounts:
            self.account_combo.set(self.settings["last_account"])
            
        self.add_acc_btn = ctk.CTkButton(account_frame, text="+ ساخت اکانت", width=80, command=self.add_account_dialog)
        self.add_acc_btn.pack(side="left", padx=5)
        
        # --- بخش انتخاب نسخه ---
        ctk.CTkLabel(self.main_frame, text="انتخاب نسخه (Version):", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        self.version_combo = ctk.CTkComboBox(self.main_frame, width=300, values=["در حال دریافت..."])
        self.version_combo.pack(pady=5)
        
        threading.Thread(target=self.load_versions, daemon=True).start()
        
        # --- دکمه‌های عملیات ---
        btn_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        btn_frame.pack(pady=20)
        
        self.skin_btn = ctk.CTkButton(btn_frame, text="🎨 اسکین", font=("Arial", 13, "bold"), 
                                      width=100, fg_color="#3a7ebf", hover_color="#2b5f8f", command=self.open_skin_dialog)
        self.skin_btn.pack(side="left", padx=5)

        # دکمه جدید: نصب ماد
        self.mod_btn = ctk.CTkButton(btn_frame, text="🔧 نصب ماد", font=("Arial", 13, "bold"), 
                                     width=100, fg_color="#b37e00", hover_color="#8a6100", command=self.open_mod_dialog)
        self.mod_btn.pack(side="left", padx=5)

        self.play_button = ctk.CTkButton(btn_frame, text="▶ بازی", font=("Arial", 16, "bold"), 
                                         height=50, width=100, fg_color="#2FA572", hover_color="#1E7A4E", command=self.start_game_thread)
        self.play_button.pack(side="left", padx=5)
        
        # --- وضعیت ---
        self.status_label = ctk.CTkLabel(self.main_frame, text="آماده", text_color="lightgray")
        self.status_label.pack(pady=(0, 20))

    def open_mod_dialog(self):
        version = self.version_combo.get()
        if not version or version == "در حال دریافت...":
            messagebox.showwarning("خطا", "لطفاً ابتدا یک نسخه را انتخاب کنید.")
            return

        # یک پنجره کوچک برای انتخاب نوع ماد لودر
        mod_dialog = ctk.CTkToplevel(self)
        mod_dialog.title("نصب ماد لودر")
        mod_dialog.geometry("400x300")
        mod_dialog.attributes("-topmost", True) # همیشه روی بقیه پنجره‌ها باشه

        ctk.CTkLabel(mod_dialog, text=f"نصب ماد لودر برای نسخه {version}", font=("Arial", 14, "bold")).pack(pady=20)
        ctk.CTkLabel(mod_dialog, text="لطفاً نوع ماد لودر را انتخاب کنید:", font=("Arial", 12)).pack(pady=5)

        loader_var = ctk.StringVar(value="fabric")
        
        # دکمه‌های رادیویی برای انتخاب لودر
        ctk.CTkRadioButton(mod_dialog, text="Fabric", variable=loader_var, value="fabric").pack(pady=5)
        ctk.CTkRadioButton(mod_dialog, text="Forge", variable=loader_var, value="forge").pack(pady=5)
        ctk.CTkRadioButton(mod_dialog, text="NeoForge", variable=loader_var, value="neoforge").pack(pady=5)

        def install_selected_loader():
            loader_id = loader_var.get()
            mod_dialog.destroy() # بستن پنجره انتخاب
            self.status_label.configure(text=f"در حال نصب {loader_id} برای {version}...")
            
            # اجرای نصب در یک ترد جداگانه تا رابط کاربری هنگ نکند
            threading.Thread(target=self.install_mod_loader, args=(version, loader_id), daemon=True).start()

        ctk.CTkButton(mod_dialog, text="شروع نصب", command=install_selected_loader, fg_color="#2FA572").pack(pady=20)

    def install_mod_loader(self, version, loader_id):
        try:
            # دریافت لودر از کتابخانه و نصب آن
            loader = minecraft_launcher_lib.mod_loader.get_mod_loader(loader_id)
            loader.install(version, self.minecraft_dir)
            
            # بعد از نصب موفق، پوشه mods را هم بساز (اگر نبود)
            mods_dir = os.path.join(self.minecraft_dir, "mods")
            if not os.path.exists(mods_dir):
                os.makedirs(mods_dir)
                
            messagebox.showinfo("موفقیت", f"{loader_id} برای نسخه {version} نصب شد!\n\nحالا می‌توانید فایل‌های .jar مادها را در پوشه mods قرار دهید.")
            self.status_label.configure(text=f"{loader_id} نصب شد.")
            
            # بعد از نصب، لیست نسخه‌ها را دوباره لود کن تا نسخه جدید (مثل fabric-loader-...) نمایش داده شود
            self.load_versions()
            
        except Exception as e:
            messagebox.showerror("خطا در نصب", f"مشکلی پیش آمد:\n{e}")
            self.status_label.configure(text="خطا در نصب ماد لودر")

    def open_skin_dialog(self):
        username = self.account_combo.get()
        if username == "اکانتی وجود ندارد" or not username:
            messagebox.showwarning("خطا", "لطفاً ابتدا یک اکانت انتخاب کنید.")
            return

        skin_path = filedialog.askopenfilename(
            title="عکس اسکین خود را انتخاب کنید",
            filetypes=[("PNG Image", "*.png")]
        )
        
        if not skin_path:
            return

        try:
            local_skin_dir = os.path.join(self.minecraft_dir, "CustomSkinLoader", "LocalSkin", "skins")
            if not os.path.exists(local_skin_dir):
                os.makedirs(local_skin_dir)

            dest_path = os.path.join(local_skin_dir, f"{username}.png")
            shutil.copy2(skin_path, dest_path)
            
            messagebox.showinfo("موفقیت", f"اسکین برای اکانت {username} ذخیره شد!\n\nنکته: برای دیدن اسکین، مود CustomSkinLoader را نصب کنید و با F5 چک کنید.")
            self.status_label.configure(text=f"اسکین {username} به‌روزرسانی شد.")
            
        except Exception as e:
            messagebox.showerror("خطا", f"مشکلی در ذخیره اسکین پیش آمد:\n{e}")

    # ... بقیه توابع (load_accounts, save_accounts, load_settings, save_settings, add_account_dialog, load_versions, start_game_thread, launch_game) دقیقاً مثل قبل هستند ...
    def load_accounts(self):
        if os.path.exists(self.accounts_file):
            with open(self.accounts_file, "r") as f:
                return json.load(f)
        return []

    def save_accounts(self):
        with open(self.accounts_file, "w") as f:
            json.dump(self.accounts, f)

    def load_settings(self):
        if os.path.exists(self.settings_file):
            with open(self.settings_file, "r") as f:
                return json.load(f)
        return {}

    def save_settings(self):
        with open(self.settings_file, "w") as f:
            json.dump(self.settings, f)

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
                self.settings["last_account"] = new_name
                self.save_settings()
                messagebox.showinfo("موفقیت", f"اکانت {new_name} ساخته شد!")
            else:
                messagebox.showwarning("توجه", "این نام قبلا ساخته شده است.")

    def load_versions(self):
        try:
            # دریافت نسخه‌های نصب شده (شامل نسخه‌های ماد لودر شده)
            installed_versions = minecraft_launcher_lib.utils.get_installed_versions(self.minecraft_dir)
            version_ids = [v["id"] for v in installed_versions]
            
            # اگر هیچ نسخه‌ای نصب نبود، لیست آنلاین را بگیر
            if not version_ids:
                versions = minecraft_launcher_lib.utils.get_version_list()
                version_ids = [v["id"] for v in versions if v["type"] == "release"]
                
            self.version_combo.configure(values=version_ids)
            
            last_version = self.settings.get("last_version")
            if last_version and last_version in version_ids:
                self.version_combo.set(last_version)
            elif version_ids:
                self.version_combo.set(version_ids[0]) 
        except Exception as e:
            self.status_label.configure(text=f"خطا در دریافت نسخه‌ها: {e}")

    def start_game_thread(self):
        selected_account = self.account_combo.get()
        selected_version = self.version_combo.get()
        
        if selected_account == "اکانتی وجود ندارد" or not selected_account:
            messagebox.showwarning("خطا", "لطفاً ابتدا یک اکانت بسازید.")
            return
            
        self.settings["last_account"] = selected_account
        self.settings["last_version"] = selected_version
        self.save_settings()
            
        self.play_button.configure(state="disabled", text="...")
        threading.Thread(target=self.launch_game, args=(selected_account, selected_version), daemon=True).start()

    def launch_game(self, username, version):
        self.status_label.configure(text=f"در حال بررسی {version}...")
        try:
            # اگر نسخه از قبل نصب نشده باشد (مثلاً نسخه vanilla)، نصبش می‌کند
            # اگر نسخه ماد لودر شده باشد، این تابع سریع رد می‌شود
            minecraft_launcher_lib.install.install_minecraft_version(version, self.minecraft_dir)
            
            self.status_label.configure(text="در حال اجرا...")
            options = {"username": username, "uuid": "", "token": "0"}
            command = minecraft_launcher_lib.command.get_minecraft_command(version, self.minecraft_dir, options)
            subprocess.Popen(command, cwd=self.minecraft_dir)
            self.status_label.configure(text=f"بازی با {username} اجرا شد!")
        except Exception as e:
            messagebox.showerror("خطا در اجرا", f"مشکلی پیش آمد:\n{e}")
            self.status_label.configure(text="خطا در اجرا")
        finally:
            self.play_button.configure(state="normal", text="▶ بازی")

if __name__ == "__main__":
    app = P350Launcher()
    app.mainloop()
