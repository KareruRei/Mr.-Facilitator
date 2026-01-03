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
            current_questions.append({"question": question, "human": [], "bot": []})

        elif text.startswith("Human:"):
            current_questions[-1]["human"].append(text.replace("Human:", "").strip())

        elif text.startswith("Bot:"):
            current_questions[-1]["bot"].append(text.replace("Bot:", "").strip())

    if current_set and current_questions:
        sets[current_set] = current_questions

    return sets

# Load questions from the Word file
question_sets = load_question_sets("questions.docx")
user_scores = {}
user_game_data = {}

@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")

@bot.command()
async def start(ctx):
    if not question_sets:
        await ctx.send("❌ No question sets found! Please check the questions file.")
        return

    set_names = list(question_sets.keys())
    reactions = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
    
    set_message = "**Choose a question set by reacting:**\n\n"
    for i, set_name in enumerate(set_names[:10]):  # Limit to 10 sets
        set_message += f"{reactions[i]} {set_name}\n"

    msg = await ctx.send(set_message)

    for i in range(len(set_names)):
        await msg.add_reaction(reactions[i])

    def check(reaction, user):
        return user == ctx.author and str(reaction.emoji) in reactions[:len(set_names)]

    try:
        reaction, _ = await bot.wait_for("reaction_add", timeout=30.0, check=check)
        choice_index = reactions.index(str(reaction.emoji))
        selected_set = set_names[choice_index]

        user_scores[ctx.author.id] = 0  # Reset user score
        user_game_data[ctx.author.id] = {
            "set": selected_set,
            "questions": question_sets[selected_set],
            "round": 0
        }

        await ctx.send(f"📖 You selected **{selected_set}**! Let's begin.")
        await play_game(ctx, ctx.author)

    except Exception:
        await ctx.send("⏳ Time's up! Please start again with `!start`.")

async def play_game(ctx, user):
    game_data = user_game_data.get(user.id)
    
    if not game_data or game_data["round"] >= 3:
        score = user_scores.get(user.id, 0)
        if score == 3:
            await ctx.send(f"🌟 Amazing! {user.mention}, you got {score}/3! You're a pro at this!")
        elif score == 2:
            await ctx.send(f"👍 Nice job, {user.mention}! You got {score}/3! Almost there!")
        else:
            await ctx.send(f"😅 Better luck next time, {user.mention}! You got {score}/3.")
        return

    question_data = game_data["questions"][game_data["round"]]
    
    # Decide how to generate responses (50% chance of mixed, 50% chance of both AI or both human)
    if random.random() < 0.5:
        # Mixed responses (1 human, 1 AI)
        response1 = random.choice(question_data["human"])
        response2 = random.choice(question_data["bot"])
    else:
        # Both AI or both Human (50% chance)
        if random.random() < 0.5:
            response1, response2 = random.sample(question_data["human"], 2)
        else:
            response1, response2 = random.sample(question_data["bot"], 2)

    responses = [response1, response2]
    random.shuffle(responses)

    msg = await ctx.send(
        f"**{question_data['question']}**\n\n"
        f"1️⃣ {responses[0]}\n"
        f"2️⃣ {responses[1]}\n\n"
        f"React with:\n"
        f"1️⃣ - First answer\n"
        f"2️⃣ - Second answer\n"
        f"🤖 - Both are AI\n"
        f"🧑‍🤝‍🧑 - Both are human"
    )

    reactions = ["1️⃣", "2️⃣", "🤖", "🧑‍🤝‍🧑"]
    for reaction in reactions:
        await msg.add_reaction(reaction)

    def check(reaction, user_reacted):
        return user_reacted == user and str(reaction.emoji) in reactions

    try:
        reaction, _ = await bot.wait_for("reaction_add", timeout=30.0, check=check)
        chosen_emoji = str(reaction.emoji)

        if chosen_emoji == "1️⃣":
            choice = 0
        elif chosen_emoji == "2️⃣":
            choice = 1
        else:
            choice = None  # This means user selected 🤖 or 🧑‍🤝‍🧑

        if choice is not None:
            correct = responses[choice] in question_data["human"]
            if correct:
                user_scores[user.id] += 1
                await ctx.send(f"✅ Correct! That was the human response, {user.mention}!")
            else:
                await ctx.send(f"❌ Oops! That was the bot response, {user.mention}.")
        else:
            if chosen_emoji == "🤖":
                if responses[0] in question_data["bot"] and responses[1] in question_data["bot"]:
                    user_scores[user.id] += 1
                    await ctx.send(f"✅ Correct! Both were AI, {user.mention}!")
                else:
                    await ctx.send(f"❌ Wrong! At least one of them was human, {user.mention}.")
            elif chosen_emoji == "🧑‍🤝‍🧑":
                if responses[0] in question_data["human"] and responses[1] in question_data["human"]:
                    user_scores[user.id] += 1
                    await ctx.send(f"✅ Correct! Both were human, {user.mention}!")
                else:
                    await ctx.send(f"❌ Wrong! At least one of them was AI, {user.mention}.")

        user_game_data[user.id]["round"] += 1
        await play_game(ctx, user)

    except Exception:
        await ctx.send(f"⏳ Time's up, {user.mention}! Moving to the next question.")
        user_game_data[user.id]["round"] += 1
        await play_game(ctx, user)

bot.run(TOKEN)
