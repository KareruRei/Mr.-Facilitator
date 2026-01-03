import discord
import random
from discord.ext import commands
from docx import Document

TOKEN = "MTM0MzM4NzA0MTU4NDM4NjIyMQ.GflTiR.rgQsz6z_1WJRYX0ujZO8d9e9Uir-odLqpMZa7k"

intents = discord.Intents.default()
intents.messages = True
intents.reactions = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Function to load question sets from a Word file
def load_question_sets(file_path):
    doc = Document(file_path)
    sets = {}
    current_set = None
    current_questions = []

    for para in doc.paragraphs:
        text = para.text.strip()

        if text.startswith("Set:"):
            if current_set and current_questions:
                sets[current_set] = current_questions
            current_set = text.replace("Set:", "").strip()
            current_questions = []
        
        elif text.startswith("Question:"):
            question = text.replace("Question:", "").strip()
            current_questions.append({"question": question, "human": [], "ai": []})

        elif text.startswith("Human:"):
            current_questions[-1]["human"].append(text.replace("Human:", "").strip())

        elif text.startswith("AI:"):
            current_questions[-1]["ai"].append(text.replace("AI:", "").strip())

    if current_set and current_questions:
        sets[current_set] = current_questions

    return sets

# Load questions
question_sets = load_question_sets("questions.docx")
user_scores = {}
user_leaderboard = {}

@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")

@bot.command()
async def start(ctx):
    if not question_sets:
        await ctx.send("❌ No question sets found! Please check the questions file.")
        return
    
    user_scores[ctx.author.id] = 0
    await play_game(ctx, ctx.author, rounds=3, endless=False, asked_questions=set())
    
    await ctx.send(f"{ctx.author.mention}, do you want to continue **Endless Mode**? (yes/no)")
    
    def check_message(m):
        return m.author == ctx.author and m.content.lower() in ["yes", "no"]
    
    try:
        msg = await bot.wait_for("message", timeout=30.0, check=check_message)
        if msg.content.lower() == "yes":
            await play_game(ctx, ctx.author, rounds=float('inf'), endless=True, asked_questions=set(), hearts=3)
    except:
        await ctx.send("⏳ No response. Ending game.")
    
    await show_leaderboard(ctx, ctx.author)

async def play_game(ctx, user, rounds, endless, asked_questions, hearts=None):
    question_count = 0  # Track number of questions asked
    
    while (endless and hearts > 0) or question_count < rounds:
        available_questions = [q for s in question_sets.values() for q in s if q["question"] not in asked_questions]
        if not available_questions:
            await ctx.send("⚠️ No more unique questions available!")
            break
        
        question_data = random.choice(available_questions)
        asked_questions.add(question_data["question"])
        
        human_response = random.choice(question_data["human"])
        bot_response = random.choice(question_data["ai"])
        responses = [human_response, bot_response]
        random.shuffle(responses)
        
        embed = discord.Embed(title="🧐 Identify the Human!", description=f"**{question_data['question']}**", color=discord.Color.orange())
        embed.add_field(name="1️⃣", value=responses[0], inline=False)
        embed.add_field(name="2️⃣", value=responses[1], inline=False)
        embed.set_footer(text="React with 1️⃣ or 2️⃣ to choose!")
        
        msg = await ctx.send(embed=embed)
        await msg.add_reaction("1️⃣")
        await msg.add_reaction("2️⃣")
        
        def check(reaction, user_reacted):
            return user_reacted == user and str(reaction.emoji) in ["1️⃣", "2️⃣"]
        
        try:
            reaction, _ = await bot.wait_for("reaction_add", timeout=120, check=check)
            choice = 0 if str(reaction.emoji) == "1️⃣" else 1
            
            correct = responses[choice] == human_response
            result_embed = discord.Embed(title="✅ Correct!" if correct else "❌ Wrong!", color=discord.Color.green() if correct else discord.Color.red())
            result_embed.add_field(name="Your Choice", value=responses[choice], inline=False)
            result_embed.add_field(name="Correct Answer", value=human_response, inline=False)
            await ctx.send(embed=result_embed)
            
            if correct:
                user_scores[user.id] = user_scores.get(user.id, 0) + 1
                user_leaderboard[user.id] = user_scores[user.id]  # Update leaderboard every time
                await show_leaderboard(ctx, user)
            else:
                if endless:
                    hearts -= 1
                    hearts_visual = "❤️ " * hearts + "💔 " * (3 - hearts)
                    hearts_embed = discord.Embed(title="💔 You lost a heart!", description=f"{hearts_visual}", color=discord.Color.red())
                    await ctx.send(embed=hearts_embed)
                    if hearts == 0:
                        await ctx.send(f"💔 {user.mention}, you've lost all your hearts! Game over!")
                        break
        except:
            await ctx.send(f"⏳ Time's up, {user.mention}! Moving to the next question.")
        
        question_count += 1

async def show_leaderboard(ctx, user):
    sorted_leaderboard = sorted(user_leaderboard.items(), key=lambda x: x[1], reverse=True)
    embed = discord.Embed(title="🏆 Leaderboard", color=discord.Color.gold())
    for i, (user_id, score) in enumerate(sorted_leaderboard[:10], start=1):
        discord_user = bot.get_user(user_id) or await bot.fetch_user(user_id)
        embed.add_field(name=f"#{i} {discord_user.name if discord_user else 'Unknown User'}", value=f"Score: {score}", inline=False)
    await ctx.send(embed=embed)

bot.run(TOKEN)
