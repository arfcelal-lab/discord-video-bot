import discord
from discord.ext import commands
import yt_dlp
import os
import asyncio

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

# Butonlu Menü Arayüzü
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

# Video İndirme Fonksiyonu (yt-dlp)
def download_video(url):
    ydl_opts = {
        'outtmpl': 'indirilen_video.%(ext)s',  # Dosya adı formatı
        'format': 'mp4/best',                  # En iyi MP4 formatı
        'quiet': True,
        'no_warnings': True
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        return filename

@bot.event
async def on_ready():
    print(f'Bot {bot.user} adıyla aktif edildi!')

# !video komutu tetiklendiğinde
@bot.command(name="video")
async def video_komutu(ctx):
    view = VideoMenu()
    await ctx.send("Hangi platformdan video indirmek istiyorsunuz? Aşağıdaki menüden seçin:", view=view)
    
    # Kullanıcının butona basmasını bekle
    await view.wait()
    
    if view.platform is None:
        return # Zaman aşımı

    # Kullanıcının göndereceği linki yakalama filtresi
    def check(m):
        return m.author == ctx.author and m.channel == ctx.channel

    try:
        # Kullanıcıya linki atması için 30 saniye süre veriyoruz
        msg = await bot.wait_for('message', check=check, timeout=30.0)
        video_url = msg.content

        # Bilgilendirme mesajı gönder ve işlemleri başlat
        durum_mesaji = await ctx.send(f"🔄 {view.platform} videosu analiz ediliyor ve indiriliyor, lütfen bekleyin...")

        # İndirme işlemini botu dondurmamak için asenkron çalıştırıyoruz
        loop = asyncio.get_event_loop()
        dosya_yolu = await loop.run_in_executor(None, download_video, video_url)

        if os.path.exists(dosya_yolu):
            await durum_mesaji.edit(content="📦 Video başarıyla indirildi! Şimdi DM kutunuza gönderiliyor...")
            
            # Kullanıcının DM kutusuna gönderim
            try:
                with open(dosya_yolu, 'rb') as f:
                    discord_dosya = discord.File(f, filename=os.path.basename(dosya_yolu))
                    await ctx.author.send(content=f"🎉 İşte istediğin {view.platform} videosu:", file=discord_dosya)
                await durum_mesaji.edit(content="✅ Video başarıyla DM kutunuza gönderildi!")
            except discord.Forbidden:
                await durum_mesaji.edit(content="❌ Videoyu DM kutunuza gönderemedim. Lütfen DM ayarlarınızın açık olduğundan emin olun.")
            
            # Sunucuda yer kaplamaması için indirilen geçici dosyayı siliyoruz
            os.remove(dosya_yolu)
        else:
            await durum_mesaji.edit(content="❌ Video indirilirken bir hata oluştu veya bağlantı geçersiz.")

    except asyncio.TimeoutError:
        await ctx.send(f"⏱️ {ctx.author.mention}, süre doldu. Lütfen komutu tekrar çalıştırın.")
    except Exception as e:
        print(f"Hata oluştu: {e}")
        await ctx.send("❌ İşlem sırasında teknik bir hata meydana geldi.")

bot.run('tokenı buraya yazın')  # Bot tokenınızı buraya ekleyin
