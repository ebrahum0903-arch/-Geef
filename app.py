from flask import Flask, render_template, request, jsonify, send_file
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
import os
import random
import string
import json
from datetime import datetime
import cv2
import numpy as np
import easyocr
import re

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

# إنشاء مجلد الرفع إذا لم يكن موجود
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# تهيئة EasyOCR للغة العربية والإنجليزية
reader = easyocr.Reader(['ar', 'en'], gpu=False)

# قوالب البطاقة القومية
templates = ["template1.jpg", "template2.jpg", "template3.jpg", "template4.jpg", "template5.jpg", "template6.jpg"]

def to_arabic_nums(text):
    western = "0123456789"
    eastern = "٠١٢٣٤٥٦٧٨٩"
    table = str.maketrans(western, eastern)
    return text.translate(table)

def fix_arabic(text):
    if not text:
        return text
    try:
        reshaped = arabic_reshaper.reshape(text)
        reversed_text = reshaped[::-1]
        return get_display(reversed_text)
    except:
        return text

def extract_info_from_image(image_path):
    """استخراج الاسم وتاريخ الميلاد من الصورة باستخدام الذكاء الاصطناعي"""
    try:
        # قراءة الصورة
        image = cv2.imread(image_path)
        
        # تحويل إلى صورة رمادية
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # تحسين الجودة
        gray = cv2.medianBlur(gray, 3)
        gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        
        # حفظ الصورة المحسنة مؤقتاً
        enhanced_path = image_path.replace('.', '_enhanced.')
        cv2.imwrite(enhanced_path, gray)
        
        # استخدام EasyOCR لقراءة النص
        results = reader.readtext(enhanced_path, detail=0)
        
        # حذف الملف المؤقت
        os.remove(enhanced_path)
        
        # دمج كل النصوص
        full_text = ' '.join(results)
        
        # استخراج الاسم (أي نص عربي طويل)
        name_pattern = r'[\u0600-\u06FF\s]{10,}'
        name_matches = re.findall(name_pattern, full_text)
        name = name_matches[0].strip() if name_matches else ""
        
        # استخراج تاريخ الميلاد (أرقام مع شرطات)
        date_pattern = r'\d{4}[/-]\d{1,2}[/-]\d{1,2}|\d{1,2}[/-]\d{1,2}[/-]\d{4}'
        date_matches = re.findall(date_pattern, full_text)
        dob = date_matches[0] if date_matches else ""
        
        return {
            'name': name,
            'dob': dob,
            'full_text': full_text
        }
        
    except Exception as e:
        print(f"خطأ في استخراج المعلومات: {e}")
        return {'name': '', 'dob': '', 'full_text': ''}

def generate_national_id():
    """توليد رقم وطني عشوائي"""
    return str(random.randint(11000000000, 29999999999))

def generate_phone():
    """توليد رقم هاتف عشوائي"""
    return to_arabic_nums("09" + "".join([str(random.randint(0,9)) for _ in range(8)]))

def create_identity_card(name, dob, template_name):
    """إنشاء البطاقة القومية الجديدة"""
    try:
        template_path = os.path.join('templates', template_name)
        img = Image.open(template_path)
        
        if img.mode == 'RGBA':
            img = img.convert('RGB')
        
        draw = ImageDraw.Draw(img)
        
        # تحميل الخطوط
        font_name = ImageFont.truetype("fonts/1b.ttf", 36)
        font_birth = ImageFont.truetype("fonts/2b.ttf", 33)
        font_id = ImageFont.truetype("fonts/2b.ttf", 33)
        font_phone = ImageFont.truetype("fonts/2b.ttf", 33)
        
        # بيانات عشوائية
        rand_id = generate_national_id()
        rand_phone = generate_phone()
        birth_place = "الخرطوم-بحري"
        address = "الثورة الحارة 21.كرري.امدرمان.الخرطوم"
        
        # الألوان
        text_color = (40, 40, 40)
        
        # الإحداثيات
        name_x, name_y = 1020, 556
        birth_x, birth_y = 1020, 621
        id_x, id_y = 1020, 751
        blood_x, blood_y = 1020, 816
        job_x, job_y = 1020, 881
        phone_x, phone_y = 1020, 946
        address_x, address_y = 1155, 1003
        
        # كتابة البيانات
        draw.text((name_x, name_y), fix_arabic(name), fill=text_color, font=font_name, anchor="ra")
        draw.text((birth_x, birth_y), dob, fill=text_color, font=font_birth, anchor="ra")
        draw.text((id_x, id_y), rand_id, fill=text_color, font=font_id, anchor="ra")
        draw.text((blood_x, blood_y), "O+", fill=text_color, font=font_id, anchor="ra")
        draw.text((job_x, job_y), "طالب", fill=text_color, font=font_id, anchor="ra")
        
        # كتابة العنوان مع "ت/"
        prefix = fix_arabic(" ت/")
        prefix_width = draw.textlength(prefix, font=font_name)
        draw.text((phone_x, phone_y), prefix, fill=text_color, font=font_name, anchor="ra")
        draw.text((phone_x - prefix_width, phone_y), rand_phone, fill=text_color, font=font_id, anchor="ra")
        draw.text((address_x, address_y + 57), fix_arabic(address), fill=text_color, font=font_id, anchor="ra")
        
        # الرقم الوطني تحت العلم
        draw.text((937, 417), rand_id, fill=text_color, font=font_id)
        
        # التوقيع
        draw.text((217, 885), fix_arabic("سلطة الإصدار"), fill=(30,30,30), font=font_name, anchor="mm")
        draw.text((217, 975), fix_arabic("لواء شرطة"), fill=(30,30,30), font=font_id, anchor="mm")
        draw.text((217, 1015), fix_arabic("أمير أحمد حسن كامل"), fill=(30,30,30), font=font_id, anchor="mm")
        
        # حفظ الصورة
        output_filename = f"card_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        output_path = os.path.join('static', 'outputs', output_filename)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        img.save(output_path)
        
        return output_path
        
    except Exception as e:
        print(f"خطأ في إنشاء البطاقة: {e}")
        return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_image():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'لا توجد صورة'}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'لم يتم اختيار صورة'}), 400
        
        # حفظ الصورة
        filename = f"upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # استخراج المعلومات
        extracted = extract_info_from_image(filepath)
        
        return jsonify({
            'success': True,
            'filename': filename,
            'extracted_name': extracted['name'],
            'extracted_dob': extracted['dob'],
            'full_text': extracted['full_text']
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/generate', methods=['POST'])
def generate_card():
    try:
        data = request.get_json()
        name = data.get('name', '')
        dob = data.get('dob', '')
        template = data.get('template', random.choice(templates))
        
        if not name or not dob:
            return jsonify({'error': 'الاسم وتاريخ الميلاد مطلوبين'}), 400
        
        # إنشاء البطاقة
        output_path = create_identity_card(name, dob, template)
        
        if output_path:
            return jsonify({
                'success': True,
                'image_url': '/' + output_path.replace('\\', '/')
            })
        else:
            return jsonify({'error': 'فشل في إنشاء البطاقة'}), 500
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/templates', methods=['GET'])
def get_templates():
    return jsonify({'templates': templates})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)