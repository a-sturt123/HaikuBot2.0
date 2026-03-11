import csv
import nltk
import requests
import random
from nltk.corpus import cmudict
from nltk.tokenize import word_tokenize
from dotenv import load_dotenv
import os

nltk.download('punkt', quiet=True)
nltk.download('cmudict', quiet=True)

# Syllable counting dictionary 
d = cmudict.dict()

# Load config values
def load_config():
    with open("config.csv", "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            return row

# Determines number of syllables in a word using the dictionary
# Returns 0 if not found
def syllable_count(word):
    word = word.lower()
    if word in d:
        return max([len(list(y for y in x if y[-1].isdigit())) for x in d[word]])
    return 0

# Generates a 5-7-5 haiku from a block of text
def generate_haiku(headline):

    # Tokenizes the text into words and keeps only words with known syllable count
    words = word_tokenize(headline)
    valid_words = [
    word.lower()
    for word in words
    if word.isalpha() and len(word) > 1 and syllable_count(word) > 0
]
    # Ensures new haiku each time
    random.shuffle(valid_words)
    
    # Recursive helper function that attempts to build a line with a target syllable count
    def build_line(words, target, current_line=None, current_syllables=0, start=0):
        if current_line is None:
            current_line = []

        if current_syllables == target:
            return current_line

        if current_syllables > target:
            return None

        for i in range(start, len(words)):
            word = words[i]
            syl = syllable_count(word)

            result = build_line(
                words,
                target,
                current_line + [word],
                current_syllables + syl,
                i + 1
            )

            if result:
                return result

        return None

    # Build first line
    line1 = build_line(valid_words, 5)
    if not line1:
        return None
    
    # Remove words used in line 1 
    remaining_words = valid_words[:]
    for word in line1:
        remaining_words.remove(word)
    
    # Build line 2  
    line2 = build_line(remaining_words, 7)
    if not line2:
        return None

    # Remove words used in line 2
    for word in line2:
        remaining_words.remove(word)

    # Build line 3
    line3 = build_line(remaining_words, 5)
    if not line3:
        return None

    # Haiku format
    line1_text = " ".join(line1).capitalize()
    line2_text = " ".join(line2).capitalize()
    line3_text = " ".join(line3).capitalize()

    # Return completed haiku
    return "\n".join([line1_text, line2_text, line3_text])

# Retrives latest news headlines from NewsAPI
def fetch_headlines(api_key):
    url = f'https://newsapi.org/v2/top-headlines?country=us&apiKey={api_key}'
    response = requests.get(url)

    data = response.json()

    if response.status_code == 200:
        headlines = [article['title'] for article in data['articles'] if article.get('title')]
        return headlines

    return []

# Completed haiku sent to discord via webhook
def send_to_discord(haiku, webhook_url):
    data = {"content": haiku}
    requests.post(webhook_url, json=data)

# Program logic
def main():

    # Load API credentials and webhook URL
    load_dotenv()
    api_key = os.getenv("NEWS_API_KEY")
    webhook_url = os.getenv("DISCORD_WEBHOOK_URL")
    
    # Fetch headlines from the news API
    headlines = fetch_headlines(api_key)
    
    # Generate haiku
    combined_text = " ".join(headlines)
    haiku = generate_haiku(combined_text)

    # If a haiku was created successfully, posts it to discord
    if haiku:
        send_to_discord(haiku, webhook_url)
        print("Posted haiku to Discord")
    else:
        # Fallback message
        print("No valid haiku found")
        send_to_discord("No valid haiku could be generated from today's headlines", webhook_url)
        


if __name__ == "__main__":
    main()
