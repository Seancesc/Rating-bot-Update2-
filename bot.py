import discord
from discord.ext import commands, tasks
from logic import DatabaseManager, hide_img, create_collage
from config import TOKEN, DATABASE
import os
import cv2

intents = discord.Intents.default()
intents.messages = True
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

manager = DatabaseManager(DATABASE)
manager.create_tables()


@bot.command()
async def start(ctx):
    user_id = ctx.author.id
    if user_id in manager.get_users():
        await ctx.send("Kamu sudah terdaftar!")
    else:
        manager.add_user(user_id, ctx.author.name)
        await ctx.send("Kamu berhasil terdaftar!")


@tasks.loop(minutes=1)
async def send_message():
    for user_id in manager.get_users():
        prize = manager.get_random_prize()
        if not prize:
            return

        prize_id, img = prize[:2]
        hide_img(img)

        user = await bot.fetch_user(user_id)
        if user:
            await send_image(user, f'hidden_img/{img}', prize_id)

        manager.mark_prize_used(prize_id)


async def send_image(user, image_path, prize_id):
    if not os.path.exists(image_path):
        return

    with open(image_path, 'rb') as img:
        file = discord.File(img)
        button = discord.ui.Button(label="Ambil!", custom_id=str(prize_id))
        view = discord.ui.View()
        view.add_item(button)
        await user.send(file=file, view=view)


@bot.event
async def on_interaction(interaction):
    if interaction.type == discord.InteractionType.component:
        prize_id = int(interaction.data['custom_id'])
        user_id = interaction.user.id

        if manager.get_winners_count(prize_id) < 3:
            res = manager.add_winner(user_id, prize_id)

            if res:
                manager.add_coins(user_id, 10)  # 🎉 tambah koin

                img = manager.get_prize_img(prize_id)
                if img and os.path.exists(f'img/{img}'):
                    with open(f'img/{img}', 'rb') as photo:
                        file = discord.File(photo)
                        await interaction.response.send_message(
                            file=file,
                            content="Selamat, kamu mendapatkan gambar! (+10 koin)"
                        )
            else:
                await interaction.response.send_message(
                    content="Kamu sudah mendapatkan gambar ini!",
                    ephemeral=True
                )
        else:
            await interaction.response.send_message(
                content="Maaf, 3 orang sudah mendapatkan gambar ini.",
                ephemeral=True
            )


@bot.command()
async def coins(ctx):
    user_id = ctx.author.id
    amount = manager.get_coins(user_id)
    await ctx.send(f"Koin kamu: {amount}")


@bot.command()
async def resend(ctx):
    user_id = ctx.author.id
    coins = manager.get_coins(user_id)

    if coins < 5:
        await ctx.send("Koin tidak cukup! Butuh 5 koin.")
        return

    prize = manager.get_random_prize()
    if not prize:
        await ctx.send("Tidak ada hadiah tersedia.")
        return

    prize_id, img = prize[:2]
    hide_img(img)

    user = await bot.fetch_user(user_id)
    await send_image(user, f'hidden_img/{img}', prize_id)

    manager.add_coins(user_id, -5)
    await ctx.send("Gambar dikirim ulang! (-5 koin)")


@bot.command()
@commands.has_permissions(administrator=True)
async def addimage(ctx):
    if not ctx.message.attachments:
        await ctx.send("Kirim gambar bersama command ini.")
        return

    attachment = ctx.message.attachments[0]
    if not os.path.exists("img"):
        os.makedirs("img")

    file_path = f"img/{attachment.filename}"
    await attachment.save(file_path)

    manager.add_prize([(attachment.filename,)])
    await ctx.send("Gambar berhasil ditambahkan!")


@bot.command()
async def rating(ctx):
    res = manager.get_rating()
    if not res:
        await ctx.send("Belum ada data.")
        return

    res = '\n'.join([f'{x[0]} - {x[1]}' for x in res])
    await ctx.send(f"Top Users:\n{res}")


@bot.command()
async def get_my_score(ctx):
    user_id = ctx.author.id

    info = manager.get_winners_img(user_id)
    prizes = [x[0] for x in info]

    if not os.path.exists("img"):
        await ctx.send("Folder img tidak ditemukan.")
        return

    all_images = os.listdir('img')

    image_paths = []
    for img in all_images:
        if img in prizes:
            image_paths.append(f'img/{img}')
        else:
            image_paths.append(f'hidden_img/{img}')

    collage = create_collage(image_paths)

    if collage is None:
        await ctx.send("Gambar tidak ditemukan.")
        return

    cv2.imwrite("collage.png", collage)
    await ctx.send(file=discord.File("collage.png"))


@bot.event
async def on_ready():
    print(f'Logged in as {bot.user}!')
    if not send_message.is_running():
        send_message.start()


bot.run(TOKEN)