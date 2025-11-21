import os 
import sqlite3 
from PIL import Image # i used pillow library
import io
import mysql.connector

IMAGES_DIR = r'C:/Path/to/pictures/directory/'
NEW_WIDTH = 480
NEW_HEIGHT = 600

def resize_to_bytes(image_path):
    with Image.open(image_path) as img:

        # Fix transparency issues before saving as JPEG
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        img = img.resize((NEW_WIDTH, NEW_HEIGHT), Image.NEAREST)

        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG', optimize=True, quality=85)

        return img_bytes.getvalue()

def update_image_blob_colunm_mysql(conn, img_bytes, item_no, barcode):

    q = f"""
        UPDATE `items`
        SET `Image Blob` = %s
        WHERE `Item No_` = %s AND `Barcode No_` = %s
        """
    params = (img_bytes, item_no, barcode)

    try:
        cursor = conn.cursor()
        cursor.execute(q, params)
    except Exception as e:
        print(f'Somethiwent wrong with {item_no}', str(e))        
        raise e

def process_images_directory_insert_them(conn):
    try:
        cursor = conn.cursor()
        cursor.execute('START TRANSACTION')
    
        for filename in os.listdir(IMAGES_DIR):
            if filename.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                parts = filename.split("_")

                # Ensure filename is correct: item + barcode + ext
                if len(parts) < 2:
                    print("Bad filename format:", filename)
                    continue

                item_no = parts[0]
                barcode = parts[1].split('.')[0]   # remove .jpg or .png

                full_path = os.path.join(IMAGES_DIR, filename)

                print(f"Processing: {filename}")

                img_bytes = resize_to_bytes(full_path)
                update_image_blob_colunm_mysql(conn, img_bytes, item_no, barcode)

        conn.commit()
        print("All images inserted successfully transaction committed")

    except Exception as e:
        conn.rollback()
        conn.close()
        print("Database restored", str(e))
        raise e    

config = {
  'user': 'dbuser',
  'password': 'dbpassword',
  'host': 'dbhost',
  'database': 'dbname',
  'raise_on_warnings': True
}

try:
    cnx = mysql.connector.connect(**config)
    print('Connection sucessfully')
    process_images_directory_insert_them(cnx)
    cnx.close()
except Exception as e:
    print('Connection Failed')
