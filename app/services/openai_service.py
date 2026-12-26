import base64
import random

import openai
from flask import current_app

from app.errors import ServiceError
from app.services import image_service, settings_service


def get_client():
    return openai.OpenAI(api_key=current_app.config["OPENAI_API_KEY"], timeout=60, max_retries=1)


def _write_caption(prompt):
    try:
        response = get_client().chat.completions.create(
            model=current_app.config["OPENAI_TEXT_MODEL"],
            reasoning_effort="low",
            messages=[{
                "role": "user",
                "content": prompt + " Reply with only the caption text, without hashtags."
            }]
        )
        text = (response.choices[0].message.content or "").strip()
    except Exception as e:
        print(f"❌ Error generating caption: {type(e).__name__}: {e}")
        raise ServiceError("Could not generate a caption. Please try again.") from e
    if not text:
        raise ServiceError("The AI returned an empty caption. Please try again.")
    return text + "\n\n" + settings_service.get_hashtags()


def generate_caption(dish_name):
    return {"caption": _write_caption(
        f"Write an Instagram caption to promote the Vietnamese dish '{dish_name}' "
        "in an appetizing, fun, and catchy way."
    )}


def generate_weather_caption(weather_data):
    if not weather_data:
        raise ServiceError("Weather data is unavailable.", status=400)

    dish_list = [name for name in image_service.get_all_images() if name != "Uncategorized"]
    selected_dish = random.choice(dish_list) if dish_list else "Vietnamese Pho"

    caption = _write_caption(
        f"Write an Instagram caption recommending {selected_dish} for a {weather_data['description']} day "
        f"with a temperature of {weather_data['temp']}°F. "
        "Make the caption appealing and cozy."
    )
    return {"caption": caption, "dish_name": selected_dish}


def generate_holiday_caption(holiday_message):
    return _write_caption(
        f"Write an Instagram caption based on this holiday info: '{holiday_message}'. "
        "Connect it to enjoying delicious Vietnamese food. Make it festive and fun."
    )


def generate_image(prompt):
    """Generate an image and return a public URL for it."""
    try:
        # GPT image models return the image data itself, never a URL.
        response = get_client().with_options(timeout=150, max_retries=0).images.generate(
            model=current_app.config["OPENAI_IMAGE_MODEL"],
            prompt=prompt,
            n=1,
            size="1024x1024",
            quality="medium",
            output_format="jpeg"
        )
        image = base64.b64decode(response.data[0].b64_json)
    except Exception as e:
        print(f"❌ Error generating image: {type(e).__name__}: {e}")
        raise ServiceError("Could not generate an image. Please try again.") from e
    # Instagram fetches the image by URL, so it has to be hosted somewhere public.
    return image_service.upload_generated_image(image)
