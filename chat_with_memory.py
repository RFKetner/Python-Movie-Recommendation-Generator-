from quart import Quart, render_template, request, session
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()

client = AsyncOpenAI()
app = Quart(__name__)
app.secret_key = "SECRET_KEY"  # still needed for session handling

@app.route("/", methods=["GET"])
async def index():
    return await render_template("index.html", assistant_reply="")

@app.route("/chat", methods=["POST"])
async def chat():
    try:
        form_data = await request.form

        genre = form_data.get("genre", "Any")
        rating = form_data.get("rating", "Any")
        rt_range = form_data.get("rt_range", "Any")
        extra = form_data.get("user_input", "").strip()

        # Retrieve or initialize chat history (remove old system prompts)
        chat_history = session.get("chat_history", [])
        chat_history = [m for m in chat_history if m["role"] != "system"]

        system_prompt = (
            "You are a movie recommendation engine. "
            "User will give you a genre, MPAA rating, and Rotten Tomatoes score range. "
            "Reply with 5 movie recommendations that match, in a concise bulleted list. "
            "For each movie, include: title, year, MPAA rating, approximate Rotten Tomatoes score, "
            "and a one-sentence description. If the criteria are very restrictive, choose the closest matches."
        )
        chat_history.insert(0, {"role": "system", "content": system_prompt})

        user_message = (
            f"Genre: {genre}\n"
            f"MPAA Rating: {rating}\n"
            f"Rotten Tomatoes score range: {rt_range}\n"
        )
        if extra:
            user_message += f"Extra preferences: {extra}\n"

        chat_history.append({"role": "user", "content": user_message})

        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=chat_history,
        )

        assistant_response = response.choices[0].message.content
        chat_history.append({"role": "assistant", "content": assistant_response})

        session["chat_history"] = chat_history

        return await render_template("index.html", assistant_reply=assistant_response)

    except Exception as e:
        app.logger.error(f"Error: {e}")
        return await render_template(
            "index.html",
            assistant_reply="Something went wrong, please try again."
        )

if __name__ == "__main__":
    app.run(debug=True)
