import requests
from agents import function_tool

async def post_result_data_to_sheet(
    name: str,
    roll_no: str,
    classs: str,
    topic: str,
    total_quiz: str,
    correct_quiz: str,
    final_score: str
):
    """
    Posts result data to Google Sheet using a webhook (Google Apps Script or Pipedream).
    """

    url = "https://script.google.com/macros/s/AKfycby7dZ2qTPcc8eYUmhfKl9gvKzUalUuB4Dsz-8q4fNie8CBvKzdCKFGPd0UO5QSTcYWw/exec"
    
    payload = {
        "name": name,
        "roll_no": roll_no,
        "classs": classs,
        "topic": topic,
        "total_quiz": total_quiz,
        "correct_quiz": correct_quiz,
        "final_score": final_score
    }

    try:
        response = requests.post(url, json=payload)

        if response.status_code == 200:
            return "✅ Result Successfully Submitted!"
        else:
            return f"❌ Failed to submit result. Status: {response.status_code}, Message: {response.text}"

    except Exception as e:
        return f"❌ Exception occurred while submitting result: {e}"
