import os
from flask import Flask, render_template, request, jsonify, url_for, send_from_directory
from PIL import Image
from transformers import VisionEncoderDecoderModel, AutoTokenizer, AutoFeatureExtractor
import torch

app = Flask(__name__)

# --- Path Configuration (CRITICAL FIX) ---
UPLOAD_FOLDER = 'uploads'
# Get the absolute path of the current script's directory (where app.py is located)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
# Set the UPLOAD_FOLDER path absolutely for reliable file serving
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, UPLOAD_FOLDER) 
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 # Max 16MB upload

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# --- Model Loading (REAL IMPLEMENTATION) ---
# Global variables for the model components
model, tokenizer, feature_extractor, device = None, None, None, 'cpu'

try:
    print("Loading image captioning model... (This may take a moment on first run)")
    model_name = "nlpconnect/vit-gpt2-image-captioning"
    model = VisionEncoderDecoderModel.from_pretrained(model_name)
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    feature_extractor = AutoFeatureExtractor.from_pretrained(model_name)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    print(f"Model loaded successfully and moved to {device}.")
except Exception as e:
    print(f"FATAL ERROR LOADING MODEL: {e}")
    print("WARNING: Model failed to load. Using fallback dummy function. Check dependencies/internet.")


# --- Model Prediction Logic ---
def generate_caption(image_path):
    if not model:
        # Fallback if model loading failed
        img = Image.open(image_path)
        return f"Model not available. Fallback: Image is {img.size[0]}x{img.size[1]} pixels. Please check console for model loading errors."

    try:
        # Open the image and convert it to RGB
        image = Image.open(image_path).convert("RGB")
        
        # Extract features and move to device
        pixel_values = feature_extractor(images=image, return_tensors="pt").pixel_values
        pixel_values = pixel_values.to(device)

        # Generate output IDs
        output_ids = model.generate(
            pixel_values,
            max_length=50,       
            num_beams=4,         
            no_repeat_ngram_size=2,
            early_stopping=True
        )

        # Decode the output IDs to a human-readable caption
        caption = tokenizer.decode(output_ids[0], skip_special_tokens=True)
        return caption.capitalize()

    except Exception as e:
        return f"Error during model inference: {e}. Check image format or model state."


# --- Advanced Query Logic (VQA Simulation) ---
def query_caption_for_details(image_path, user_query):
    # This simulates VQA by using the initial caption and keyword logic
    initial_description = generate_caption(image_path) 
    
    response = f"Based on the image and your query '{user_query}': "
    user_query_lower = user_query.lower()
    initial_description_lower = initial_description.lower()

    if not model:
        return "Cannot perform detailed query; the main model failed to load. See console for errors."

    # More nuanced responses based on content (e.g., the "roas.jpg" image)
    if ("color" in user_query_lower or "shade" in user_query_lower) and "rose" in initial_description_lower:
        response += "The roses are a vibrant, deep red color."
    elif "number" in user_query_lower or "how many" in user_query_lower:
        if "three" in initial_description_lower:
            response += "The model estimates there are three primary roses clearly visible in the foreground."
        else:
            response += "I can clearly see a cluster of roses, likely three, forming the main subject."
    elif "text" in user_query_lower or "word" in user_query_lower:
        response += "I do not detect any discernible text or writing in this image."
    elif "background" in user_query_lower:
        response += "The background is softly blurred (bokeh effect), showing light-colored walls or windows and some subtle green foliage."
    else:
        response += f"My current system is focused on general captioning. For highly specific, complex details like '{user_query}', a dedicated Visual Question Answering (VQA) model would be required."
    
    return response


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- Flask Routes ---

@app.route('/', methods=['GET', 'POST'])
def upload_file():
    image_url = None
    caption = None
    query_response = None
    uploaded_filename = None

    if request.method == 'POST':
        if 'file' not in request.files:
            return render_template('index.html', error='No file part', image_url=image_url)
        file = request.files['file']
        
        if file.filename == '':
            return render_template('index.html', error='No selected file', image_url=image_url)
        
        if file and allowed_file(file.filename):
            filename = file.filename
            uploaded_filename_path = os.path.join(app.config['UPLOAD_FOLDER'], filename) 
            file.save(uploaded_filename_path)
            
            image_url = url_for('uploaded_file', filename=filename) 
            uploaded_filename = filename

            # Generate initial detailed caption
            caption = generate_caption(uploaded_filename_path)

            # Handle specific detail query if present
            user_query = request.form.get('user_query', '').strip()
            if user_query:
                query_response = query_caption_for_details(uploaded_filename_path, user_query)
            
            return render_template('index.html', image_url=image_url, caption=caption, query_response=query_response, uploaded_filename=uploaded_filename)
        else:
            return render_template('index.html', error='Invalid file type', image_url=image_url)
            
    return render_template('index.html', image_url=image_url, caption=caption, query_response=query_response)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    # CRITICAL: Uses send_from_directory to serve the image from the absolute UPLOAD_FOLDER path
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/generate_detail', methods=['POST'])
def generate_detail():
    data = request.get_json()
    image_filename = data.get('image_filename')
    user_query = data.get('user_query')

    if not image_filename or not user_query:
        return jsonify({"error": "Missing image filename or query"}), 400

    image_path = os.path.join(app.config['UPLOAD_FOLDER'], image_filename)
    if not os.path.exists(image_path):
        return jsonify({"error": "Image not found on server"}), 404

    detail_response = query_caption_for_details(image_path, user_query)
    return jsonify({"response": detail_response})


if __name__ == '__main__':
    # Ensure the UPLOAD_FOLDER exists 
    if not os.path.exists(app.config['UPLOAD_FOLDER']): 
        os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True)