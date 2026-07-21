from flask import Flask
from threading import Thread
import os
import asyncio
import discord
from discord.ext import commands
import yt_dlp
from dotenv import load_dotenv

# 1. RENDER PORT HATASINI ENGELLEYEN WEB SUNUCUSU (KEEP ALIVE)
app = Flask('')

@app.route('/')
def home():
    return "Bot sorunsuz çalışıyor ve port dinleniyor!"

def run():
    # Render'ın zorunlu koştuğu port numarasını yakalıyoruz
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.start()

# 2. DISCORD BOT AYARLARI
load_dotenv()
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

# Butonlu Seçim Menüsü Arayüzü
class VideoMenu(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=60)
        self.platform = None

    @discord.ui.button(label="TikTok Video İndir", style=discord.ButtonStyle.success, emoji="🎵")
    async def tiktok_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.platform = "TikTok"
        await interaction.response.send_message("Lütfen indirmek istediğiniz **TikTok** video bağlantısını buraya mesaj olarak gönderin.", ephemeral=True)
        self.stop()

    @discord.ui.button(label="Instagram Video İndir", style=discord.ButtonStyle.primary, emoji="📸")
    async def instagram_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.platform = "Instagram"
        await interaction.response.send_message("Lütfen indirmek istediğiniz **Instagram (Reels/Post)** video bağlantısını buraya mesaj olarak gönderin.", ephemeral=True)
        self.stop()

# Doğrudan Video İndirme Motoru (yt-dlp)
def download_video(url):
    ydl_opts = {
        'outtmpl': 'indirilen_video.%(ext)s',  # Dosya adı şablonu
        'format': 'mp4/best',                  # En kararlı MP4 formatı
        'quiet': True,
        'no_warnings': True
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        return filename

@bot.event
async def on_ready():
    print(f'Bot {bot.user} adıyla aktif edildi ve sunuculara bağlandı!')

# !video komutu tetiklendiğinde çalışan ana mekanizma
@bot.command(name="video")
async def video_komutu(ctx):
    view = VideoMenu()
    await ctx.send("Hangi platformdan video indirmek istiyorsunuz? Aşağıdaki menüden seçin:", view=view)
    
    # Kullanıcının bir butona basmasını bekliyoruz
    await view.wait()
    
    if view.platform is None:
        return  # 60 saniye boyunca işlem yapılmazsa iptal et

    # Kullanıcının komutu yazdığı kanaldan gelen mesajı filtreleme
    def check(m):
        return m.author == ctx.author and m.channel == ctx.channel

    try:
        # Linki göndermesi için kullanıcıya 30 saniye süre tanıyoruz
        msg = await bot.wait_for('message', check=check, timeout=30.0)
        video_url = msg.content

        durum_mesaji = await ctx.send(f"🔄 {view.platform} videosu analiz ediliyor ve indiriliyor, lütfen bekleyin...")

        # Botun donmasını engellemek için indirme işlemini asenkron çalıştırıyoruz
        loop = asyncio.get_event_loop()
        dosya_yolu = await loop.run_in_executor(None, download_video, video_url)

        if os.path.exists(dosya_yolu):
            await durum_mesaji.edit(content="📦 Video başarıyla indirildi! Şimdi DM kutunuza gönderiliyor...")
            
            # Videoyu kullanıcının DM kutusuna dosya olarak yolla
            try:
                with open(dosya_yolu, 'rb') as f:
                    discord_dosya = discord.File(f, filename=os.path.basename(dosya_yolu))
                    await ctx.author.send(content=f"🎉 İşte istediğin {view.platform} videosu:", file=discord_dosya)
                await durum_mesaji.edit(content="✅ Video başarıyla DM kutunuza gönderildi!")
            except discord.Forbidden:
                await durum_mesaji.edit(content="❌ Videoyu DM kutunuza gönderemedim. Lütfen Discord Ayarları > Gizlilik bölümünden DM kutunuzu yabancılara açın.")
            
            # Sunucu diskinde yer kaplamaması için geçici dosyayı siliyoruz
            os.remove(dosya_yolu)
        else:
            await durum_mesaji.edit(content="❌ Video indirilirken bir hata oluştu veya bağlantı geçersiz.")

    except asyncio.TimeoutError:
        await ctx.send(f"⏱️ {ctx.author.mention}, süre doldu. Lütfen `!video` komutunu tekrar çalıştırın.")
    except Exception as e:
        print(f"Hata oluştu: {e}")
        await ctx.send("❌ İşlem sırasında teknik bir hata meydana geldi.")

# 3. SİSTEMİ BAŞLATMA
keep_alive()  # Önce sahte web sunucusunu açarak Render'ı mutlu ediyoruz
bot.run(os.environ.get('DISCORD_TOKEN'))  # Ardından Discord botuna giriş yapıyoruz
