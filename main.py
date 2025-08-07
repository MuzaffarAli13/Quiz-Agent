from agents import Agent, Runner, OpenAIChatCompletionsModel, set_tracing_disabled
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os
import streamlit as st
import asyncio
import json
import re
from instructions import instructions
# Load API Key and Model
load_dotenv()
set_tracing_disabled(True)

API = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-2.5-flash"

external_client = AsyncOpenAI(
    api_key=API,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

model = OpenAIChatCompletionsModel(
    model=MODEL,
    openai_client=external_client
)

quiz_agent = Agent(
    name="Quiz Agent",
    instructions=instructions,
    model=model,
)

# Extract JSON from assistant's response
def extract_question_data(response):
    try:
        match = re.search(r"```json\n(.*?)\n```", response, re.DOTALL)
        if match:
            return json.loads(match.group(1))
        else:
            return None
    except Exception:
        return None

# UI setup
st.set_page_config(page_title="Quiz Agent", page_icon="🧠")
st.title("🧠 Quiz Agent")

# Initialize session state
if "step" not in st.session_state:
    st.session_state.step = 1
if "history" not in st.session_state:
    st.session_state.history = []

# Step 1: Quiz Information
if st.session_state.step == 1:
    st.subheader("Step 1: Quiz Information")
    subject = st.text_input("Subject")
    topic = st.text_input("Topic")
    level = st.radio("Level", ["Easy", "Medium", "Hard"])
    num_questions = st.number_input("How many questions?", min_value=1, max_value=20, value=5)

    if st.button("➡️ Next"):
        if subject and topic:
            st.session_state.quiz_info = {
                "subject": subject,
                "topic": topic,
                "level": level,
                "num_questions": num_questions
            }
            st.session_state.step = 2
            st.rerun()
        else:
            st.warning("Please fill all the fields.")

# Step 2: Student Info
elif st.session_state.step == 2:
    st.subheader("Step 2: Student Information")
    name = st.text_input("Name")
    student_class = st.text_input("Class")
    roll_no = st.text_input("Roll No")

    if st.button("▶️ Start Quiz"):
        if name and student_class and roll_no:
            st.session_state.student_info = {
                "name": name,
                "class": student_class,
                "roll_no": roll_no
            }
            st.session_state.step = 3
            st.session_state.current_question = 1
            st.session_state.total_questions = st.session_state.quiz_info["num_questions"]
            st.session_state.score = 0
            st.session_state.answers = []
            st.rerun()
        else:
            st.warning("Please enter all student details.")

# Step 3: Quiz Questions
elif st.session_state.step == 3:
    st.subheader(f"Step 3: Question {st.session_state.current_question} of {st.session_state.total_questions}")

    if st.session_state.current_question == 1 and not st.session_state.history:
        intro_prompt = f"""
Start a quiz for the following details:

Subject: {st.session_state.quiz_info['subject']}
Topic: {st.session_state.quiz_info['topic']}
Level: {st.session_state.quiz_info['level']}
Number of Questions: {st.session_state.quiz_info['num_questions']}

Student Name: {st.session_state.student_info['name']}
Class: {st.session_state.student_info['class']}
Roll No: {st.session_state.student_info['roll_no']}

Ask the first question.
"""
        st.session_state.history.append({"role": "user", "content": intro_prompt})

        with st.spinner("Getting first question..."):
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(
                Runner.run(
                    starting_agent=quiz_agent,
                    input=st.session_state.history
                )
            )
            st.session_state.history.append({"role": "assistant", "content": result.final_output})

    # Display question
    last_response = st.session_state.history[-1]["content"]
    q_data = extract_question_data(last_response)

    if q_data:
        st.markdown(f"**{q_data['question']}**")

        # Use full option texts in radio
        options = q_data.get("options", [])
        user_answer = st.radio("Your Answer", options, format_func=lambda x: x)

        if st.button("Next ➡️"):
            # Extract selected key from full text like "b) He goes..."
            selected_key = next((opt[0].lower() for opt in options if opt == user_answer), None)
            st.session_state.answers.append(selected_key)

            # Scoring: compare using option key
            if "answer" in q_data and selected_key == q_data["answer"].lower():
                st.session_state.score += 1

            st.session_state.current_question += 1

            # Get next question
            if st.session_state.current_question <= st.session_state.total_questions:
                st.session_state.history.append({"role": "user", "content": f"My answer is: {user_answer}. Ask next question."})
                with st.spinner("Getting next question..."):
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    result = loop.run_until_complete(
                        Runner.run(
                            starting_agent=quiz_agent,
                            input=st.session_state.history
                        )
                    )
                    st.session_state.history.append({"role": "assistant", "content": result.final_output})
                st.rerun()
            else:
                st.session_state.step = 4
                st.rerun()

# Step 4: Final Result
elif st.session_state.step == 4:
    st.subheader("🎉 Quiz Completed!")

    total = st.session_state.total_questions
    correct = st.session_state.score
    total_score = correct * 2  # Each question = 2 points
    given_answers = st.session_state.answers

    st.success(f"🎯 You scored **{total_score} out of {total * 2}**")

    st.markdown("### 📋 Detailed Answer Review")

    for i in range(total):
        q_response = st.session_state.history[i * 2 + 1]["content"]
        q_data = extract_question_data(q_response)

        if not q_data:
            continue

        question_text = q_data.get("question", f"Question {i+1}")
        options = q_data.get("options", [])
        correct_option_key = q_data.get("answer")
        correct_option_text = next((opt for opt in options if opt.startswith(f"{correct_option_key})")), "Unknown")

        user_ans_key = given_answers[i]
        user_ans_text = next((opt for opt in options if opt.startswith(f"{user_ans_key})")), "Unknown")

        result_icon = "✅ Correct" if user_ans_key == correct_option_key else "❌ Wrong"

        st.markdown(f"**Q{i+1}: {question_text}**")
        st.markdown(f"- Your answer: **{user_ans_text}**")
        st.markdown(f"- Correct answer: **{correct_option_text}**")
        st.markdown(f"- Result: {result_icon}")
        st.markdown("---")
        # Post result to sheet
    try:
        from post_result import post_result_data_to_sheet
    
        name = st.session_state.student_info["name"]
        roll_no = st.session_state.student_info["roll_no"]
        classs = st.session_state.student_info["class"]
        topic = st.session_state.quiz_info["topic"]
        total_quiz = str(total)
        correct_quiz = str(correct)
        final_score = str(total_score)
         
        response = asyncio.run(post_result_data_to_sheet(name, roll_no, classs, topic, total_quiz, correct_quiz, final_score))
        st.info(f"📤 Result submitted: {response}")
    except Exception as e:
        st.warning(f"❌ Failed to submit result: {e}")


if st.button("🔁 Restart Quiz"):
    st.session_state.clear()
    st.rerun()
