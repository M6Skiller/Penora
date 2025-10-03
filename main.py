import logging
import datetime

import mysql.connector
import telebot
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup

from Config import *


bot = telebot.TeleBot(API_TOKEN)

# -------------------------------------- Variables -------------------------------------------

commands = {
    'start': 'استارت دوباره ی ربات ↩️',
    'help': 'لیست دستورات و توضیحات آنها 📜',
}

admin_commands = {
    'add_product': 'اضافه کردن محصولی جدید ➕',
    'edit_product': 'تغییر دادن اطلاعات محصول 🔁'
}

user_step = {}    # {cid: step}

channel_cid = "@Penora_market"

cart = {229697988: {1:2,2:3}}      # {cid: {product_id: qty}}
favorite = {}   # {cid: [product_id]}

categories = {'1' : 'لوازم تحریر ✏️', '2' : 'لوازم کاغذی 📄', '3' : 'لوازم اداری 🗂️', '4' : 'لوازم هنری 🎨', '5' : 'لوازم مدرسه 🎒'}

score_products = {}  # This dictionary used to filter most popular  -->  {product : score} --->  add to favorite +1  and  buying product +1

address_saver = {}   # {cid: address}

postal_saver = {}  # {cid: postal}

data_saver = {}      # saving user's data for using

# --------------------------------------- Logging -------------------------------------------

logging.basicConfig(
    filename='logging.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


def listener(messages):
    for message in messages:
        cid = message.chat.id
        first_name = message.chat.first_name
        username = message.chat.username

        try:
            with mysql.connector.connect(**config) as conn:
                with conn.cursor() as cur:
                    cur.execute('SELECT * FROM users WHERE CID=%s', (cid,))
                    result = cur.fetchone()
                    if result:
                        cur.execute(
                            'UPDATE users SET NAME=%s, USERNAME=%s, LAST_ACTIVE_AT=%s WHERE CID=%s',(first_name, username, datetime.datetime.now(), cid))
                    else:
                        cur.execute(
                            'INSERT INTO users(CID, NAME, USERNAME, JOIN_AT, LAST_ACTIVE_AT) VALUES (%s, %s, %s, %s, %s)',
                            (cid, first_name, username, datetime.datetime.now(),datetime.datetime.now()))
                    conn.commit()

        except Exception as e:
            logging.error(f"There is a error in inserting user's information! - Error: {repr(e)}")

        cart.setdefault(cid, {})
        favorite.setdefault(cid, [])

        user_info = f'{first_name} [{cid}]'

        if message.content_type == 'text':
            content = f'Text Message: "{message.text}"'
        elif message.content_type == 'photo':
            photo_id = message.photo[-1].file_id
            content = f'New Photo Received - Photo ID: {photo_id}'
        elif message.content_type == 'document':
            file_id = message.document.file_id
            content = f'New Document Received - File ID: {file_id}'
        else:
            content = f'Another Content Received: {message.content_type}'

        log = f'{user_info}: {content}'
        print(log)
        logging.info(log)

bot.set_update_listener(listener)


# --------------------------------------- Mysql helper -------------------------------------------

def insert_add_product(name, desc, price, inv, discount, category, photo_id):

    price = int(price)
    inv = int(inv)
    discount = int(discount)
    category = int(category)

    try:
        with mysql.connector.connect(**config) as conn:
            with conn.cursor() as cur:
                query = (
                    'INSERT INTO products(NAME, DESCRIPTION, PRICE, INV, DISCOUNT, CATEGORY, PHOTO_ID) '
                    'VALUES (%s, %s, %s, %s, %s, %s, %s)'
                )
                cur.execute(query, (name, desc, price, inv, discount, category, photo_id))
                conn.commit()
                product_id = cur.lastrowid
                return True, product_id

    except Exception as e:
        logging.error(f'Database Error - Stoped inserting {name}: {repr(e)}')
        return False, repr(e)
    

def get_info_product(product_id):
    try:
        with mysql.connector.connect(**config) as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute('SELECT * FROM products WHERE PRODUCT_ID=%s', (product_id,))
                info = cur.fetchone()
                if info == None:
                    reason = f'There is no product with {product_id} id.'
                    logging.warning(reason)
                    return False, None
                
                return True, info
            
    except Exception as e:
        logging.error(f"Getting product's information error! - Error: {repr(e)}")
        return False, repr(e)
    

def update_product_info(edit_info, value, product_id):
    edit_info = edit_info.upper()
    try:
        with mysql.connector.connect(**config) as conn:
            with conn.cursor(dictionary=True) as cur:
                ALLOWED_FIELDS = {'NAME','DESCRIPTION','PRICE','INV','DISCOUNT','CATEGORY','PHOTO_ID'}
                field = edit_info.upper()
                if field not in ALLOWED_FIELDS:
                    return False
                query = f'UPDATE products SET {field}'
                query += '=%s WHERE PRODUCT_ID=%s'
                cur.execute(query, (value, int(product_id)))
                conn.commit()
                return True
    except Exception as e:
        logging.error(f"Updating product's error - Error: {repr(e)}")
        return False

# --------------------------------------- Helper function -------------------------------------------

def caption_product(name, desc, price, inv, discount, product_id, cid, for_channel=False):
    price = int(price)
    inv = int(inv)

    

    if int(discount) != 0:
        final_price = round(price * (1 - (discount / 100)))
        result_price = f'''
💰 قیمت قبلی: {price:,} تومان\n🔥 تخفیف: %{discount}\n✅ قیمت نهایی: {final_price:,} تومان'''
        
    else:
        result_price = f"💰 قیمت: {price:,} تومان"

    if not for_channel:
        if cid in admins_list:
            text = f'''
◾ ID: {product_id}

◾ {name}
◾ {desc}

{result_price}'''
            
        else:              # --> این else برای ادمین نبودن کاربر است
            text = f'''
◾ {name}
◾ {desc}

{result_price}'''
            
    else:                # این else برای برای چنل نبودن تکست است
        text = f'''
◾ {name}
◾ {desc}

{result_price}'''


    if inv == 0:
        text += f'\n\nاین محصول در حال حاضر موجود نیست ❌'
    elif inv <= 3:
        text += f'\n\nفقط {inv} عدد باقی مانده ⚠️'

    if for_channel:
        text += (f'''\n\n
🛒 برای خرید کلیک کنید:\n
👉 [BUY](https://t.me/PenoraBot?start=product_{product_id})''')

    return text

# --------------------------------------- Commands -------------------------------------------

@bot.message_handler(commands=['start'])
def send_welcome(message):
    cid = message.chat.id

    text = """
👋 سلام! به Penora خوش اومدی! 🎉
اینجا فروشگاه تخصصی لوازم تحریر، طراحی، نقاشی و لوازم اداریه.
هر چی برای خلاقیت و کار نیاز داری اینجاست! ✏️🎨📚

برای دیدن دستورات، از /help استفاده کن.
"""

    parts = message.text.split()
    if len(parts) == 1:
        bot.send_message(cid, text, reply_markup=start_markup())
    
    else:
        bot.send_message(cid, text)
        
    if len(parts) > 1 and parts[-1].startswith('product'):
        second_part = parts[-1]
        _, product_id = second_part.split('_')
        product_id = int(product_id)
        status, info = get_info_product(product_id)

        if not status:
            bot.send_message(cid, f'خطا در دریافت اطلاعات محصول ❌')
            return
        
        if info == None:
            bot.send_message(cid, 'چنین محصولی در انبار نگهداری نمی شود. ❌')
            return
        
        name = info['NAME']
        desc = info['DESCRIPTION']
        price = info['PRICE']
        inv = info['INV']
        discount = info['DISCOUNT']
        photo_id = info['PHOTO_ID']

        caption = caption_product(name, desc, price, inv, discount, product_id, cid)
        bot.send_photo(cid, photo_id, caption=caption, reply_markup=product_details_markup(cid, product_id, 1))


@bot.message_handler(commands=['help'])
def command_help(message):
    cid = message.chat.id

    help_text = "───── 📜 لیست دستورات فروشگاه ─────\n\n"
    for cmd, desc in commands.items():
        help_text += f"/{cmd}\n  » {desc}\n\n"

    if cid in admins_list:
        help_text += "───── 📌لیست دستورات ادمین ها ─────\n\n"
        for cmd, desc in admin_commands.items():
            help_text += f"/{cmd}\n  » {desc}\n\n"

    bot.send_message(cid, help_text)




@bot.message_handler(commands=['add_product'])
def add_product(message):
    cid = message.chat.id
    if cid in admins_list:
        bot.reply_to(
        message,
        '''👇لطفاً عکس محصول را به همراه کپشن آن با فرمت زیر ارسال کنید
                 
نام:
توضیحات:
قیمت (تومان):
موجودی:
تخفیف (0-100):
دسته بندی (1-5):
''')
        user_step[cid] = 'add_product'
    else:
        default_message(message)


@bot.message_handler(content_types=['photo'])
def get_photo_caption_product(message):
    cid = message.chat.id

    if cid in admins_list and user_step.get(cid) == 'add_product':
        caption = message.caption
        if not caption:
            bot.send_message(cid, 'لطفاً عکس محصول را به همراه کپشن آن ارسال کنید. ❌')
            user_step[cid] = None
            return

        try:
            lines = caption.split('\n')
            name = [line.split(':')[-1] for line in lines if line.startswith('نام')][0].strip()
            desc = [line.split(':')[-1] for line in lines if line.startswith('توضیحات')][0].strip()
            price = int([line.split(':')[-1] for line in lines if line.startswith('قیمت')][0])
            inv = int([line.split(':')[-1] for line in lines if line.startswith('موجودی')][0])
            category_number = int([line.split(':')[-1] for line in lines if line.startswith('دسته بندی')][0])
            discount = int([line.split(':')[-1] for line in lines if line.startswith('تخفیف')][0])
            if not 0 <= discount <= 100:
                bot.send_message(cid, 'تخفیف وارد شده باید بین 0 تا 100 باشد. ❌')
                user_step[cid] = None
                return
        except Exception:
            bot.send_message(cid, 'فرمت کپشن محصول نامنساب است. ❌')
            user_step[cid] = None
            return

        photo_id = message.photo[-1].file_id
        status, product_id = insert_add_product(name, desc, price, inv, discount, category_number, photo_id)

        if not status:
            bot.send_message(cid, f'خطا در ذخیره سازی محصول. ❌\nخطا: {product_id}')
            user_step[cid] = None
            return
        
        score_products[product_id] = 0

        caption = caption_product(name, desc, price, inv, discount, product_id, cid, for_channel=True)
        bot.send_photo(channel_cid, photo_id, caption=caption, parse_mode='MarkdownV2')
        bot.send_message(cid, 'محصول با موفقیت در پایگاه داده ذخیره شد. ✅')

        user_step[cid] = None
    
    elif cid in admins_list and user_step.get(cid, '').startswith('edit_step2/photo'):
        photo_id = message.photo[-1].file_id
        product_id = user_step[cid].split('/')[-1]
        product_id = int(product_id)

        status = update_product_info('photo_id', photo_id, product_id)

        if status:
            bot.send_message(cid, 'عکس محصول مورد نظر با موفقیت تغییر کرد ✅')
        else:
            bot.send_message(cid, 'خطا در تغییر عکس محصول ❌')

        user_step[cid] = None

    elif user_step[cid] == 'send_receipt':
        photo_id = message.photo[-1].file_id
        price = data_saver[cid].get('final_price')
        bot.send_photo(developer_cid, photo_id, caption=f'قیمت: {price}\nچت آی دی کاربر: {cid}', reply_markup=confirm_receipt())

        bot.send_message(cid, 'رسید واریزی شما در حال بررسی است. این عمل ممکن است ساعت ها طول بکشد. منتظر بمانید. ✅')

    else:
        default_message(message)


@bot.message_handler(commands=['edit_product'])
def edit_product_command(message):
    cid = message.chat.id

    if cid in admins_list:
        bot.send_message(cid, 'لطفاً آیدی محصول مورد نظر را جهت تغییر دادن اطلاعات محصول وارد کنید.')
        user_step[cid] = 'edit_product'
    else:
        default_message(message)


bot.message_handler(func=lambda message: user_step.get(message.chat.id, '') == 'edit_product')
def edit_product(message):
    cid = message.chat.id
    product_id = message.text

    try:
        product_id = int(product_id)
    except:
        bot.reply_to(message, 'مقدار وارد شده نامعتبر است ❌ لطفاً آیدی محصول مورد نظر را وارد کنید:')
        return
    
    try:
        with mysql.connector.connect(**config) as conn:
            with conn.cursor(dictionary=True) as cur:
                query = 'SELECT * FROM products WHERE PRODUCT_ID=%s'
                cur.execute(query, (product_id,))
                info = cur.fetchone()
    except Exception as e:
        logging.error(f"Getting product's information error - Error: {repr(e)}")
        bot.send_message(cid, 'خطا در دریافت اطلاعات محصول ❌')
        user_step[cid] = None
        return

    if info is None or len(info) == 0:
        logging.warning(f'There is no product with {product_id} ID')
        bot.send_message(cid, 'هیچ محصولی با این آیدی وجود ندارد ❌')
        user_step[cid] = None
        return
    
    bot.send_message(cid, 'کدام مورد از محصول را می خواهید تغییر دهید؟', edit_product_markup(product_id))




@bot.message_handler(commands=['delete_product'])
def edit_product_command(message):
    cid = message.chat.id

    if cid in admins_list:
        bot.send_message(cid, 'لطفاً آیدی محصول مورد نظر را جهت حذف محصول وارد کنید.')
        user_step[cid] = 'delete_product'
    else:
        default_message(message)


bot.message_handler(func=lambda message: user_step.get(message.chat.id, '') == 'delete_product')
def edit_product(message):
    cid = message.chat.id
    product_id = message.text

    try:
        product_id = int(product_id)
    except:
        bot.reply_to(message, 'مقدار وارد شده نامعتبر است ❌ لطفاً آیدی محصول مورد نظر را وارد کنید:')
        return
    
    try:
        with mysql.connector.connect(**config) as conn:
            with conn.cursor(dictionary=True) as cur:
                query = 'SELECT * FROM products WHERE PRODUCT_ID=%s'
                cur.execute(query, (product_id,))
                info = cur.fetchone()
    except Exception as e:
        logging.error(f"Getting product's information error - Error: {repr(e)}")
        bot.send_message(cid, 'خطا در دریافت اطلاعات محصول ❌')
        user_step[cid] = None
        return

    if info is None or len(info) == 0:
        logging.warning(f'There is no product with {product_id} ID')
        bot.send_message(cid, 'هیچ محصولی با این آیدی وجود ندارد ❌')
        user_step[cid] = None
        return
    
    try:
        with mysql.connector.connect(**config) as conn:
            with conn.cursor() as cur:
                query = 'DELETE FROM products WHERE product_id = %s'
                cur.execute(query, (product_id,))
                conn.commit()

    except Exception as e:
        logging.error(f"Getting product's information error - Error: {repr(e)}")
        bot.send_message(cid, 'خطا در حذف محصول ❌')
        return

    bot.send_message(cid, 'محصول مورد نظر با موفقیت حذف شد ✅')


# --------------------------------------- Markup -------------------------------------------

def confirm_receipt():
    markup = InlineKeyboardMarkup()

    markup.add(InlineKeyboardButton('تایید ✅', callback_data='confirm/yes'))
    markup.add(InlineKeyboardButton('رد ❌', callback_data='confirm/no'))

    return markup

def edit_product_markup(product_id):
    markup = InlineKeyboardMarkup()

    markup.add(InlineKeyboardButton('نام', callback_data=f'edit_name/{product_id}'))
    markup.add(InlineKeyboardButton('توضیحات', callback_data=f'edit_desc/{product_id}'))
    markup.add(InlineKeyboardButton('قیمت', callback_data=f'edit_price/{product_id}'))
    markup.add(InlineKeyboardButton('موجودی', callback_data=f'edit_inv/{product_id}'))
    markup.add(InlineKeyboardButton('تخفیف', callback_data=f'edit_dis/{product_id}'))
    markup.add(InlineKeyboardButton('دسته بندی', callback_data=f'edit_cat/{product_id}'))
    markup.add(InlineKeyboardButton('عکس', callback_data=f'edit_photo/{product_id}'))
    markup.add(InlineKeyboardButton('انصراف ✖️', callback_data='cancel'))

    return markup


def filter_markup():
    markup = InlineKeyboardMarkup()

    button_highest = InlineKeyboardButton('گران ترین ⬆️', callback_data='filter/highest')
    button_lowest = InlineKeyboardButton('ارزان ترین ⬇️', callback_data='filter/lowest')
    button_discount = InlineKeyboardButton('تخفیف‌ دار 🔥', callback_data='filter/discount')
    button_newest = InlineKeyboardButton('جدید ترین 🆕', callback_data='filter/newest')
    button_popular = InlineKeyboardButton('محبوب ترین ⭐', callback_data='filter/popular')
    button_range = InlineKeyboardButton('بازه‌ی قیمتی 💵', callback_data='filter/range')
    button_return = InlineKeyboardButton('بازگشت  🔙', callback_data='filter/return')

    markup.add(button_popular)
    markup.add(button_newest)
    markup.add(button_highest)
    markup.add(button_lowest)
    markup.add(button_discount)
    markup.add(button_range)
    markup.add(button_return)

    return markup

def category_markup():
    markup = InlineKeyboardMarkup()

    for category_number, category in categories.items():
        markup.add(InlineKeyboardButton(category, callback_data=f'category/{category_number}'))

    markup.add(InlineKeyboardButton('بازگشت 🔙', callback_data='category/return'))

    return markup


def category_products_markup(category_number, call_id):
    markup = InlineKeyboardMarkup()

    try:
        with mysql.connector.connect(**config) as conn:
            with conn.cursor(dictionary=True) as cur:
                query = 'SELECT * FROM products WHERE CATEGORY=%s'
                cur.execute(query, (category_number,))
                info = cur.fetchall()

                
    except Exception as e:
        logging.error(f"Getting product's information! - Error: {repr(e)}")
        return
    
    if info:
        for product in info:
            product_id = product['PRODUCT_ID']
            name = product['NAME']
            markup.add(InlineKeyboardButton(name,callback_data=f'category/{category_number}/{product_id}'))
    else:
        bot.answer_callback_query(call_id, 'خطا در دریافت اطلاعات محصول ❌')

    markup.add(InlineKeyboardButton('بازگشت به منوی اصلی 🔙', callback_data=f'category/{category_number}/return'))

    return markup




def start_markup():
    markup = InlineKeyboardMarkup()

    button_category = InlineKeyboardButton('دسته بندی 📦', callback_data='category')
    button_filter = InlineKeyboardButton('مرتب سازی 🧾', callback_data='filter')
    button_search = InlineKeyboardButton('جستجو 🔍', callback_data='search')
    button_show_cart = InlineKeyboardButton('سبد خرید 🛒', callback_data='show_cart')
    button_favorite = InlineKeyboardButton('علاقه مندی ها ♥️', callback_data='show_favorite')
    button_order = InlineKeyboardButton('سفارش های من 📜', callback_data='my_orders')
    button_help = InlineKeyboardButton('پشتیبانی ☎️', callback_data='support')
    button_support = InlineKeyboardButton('راهنما 📖', callback_data='help')

    markup.add(button_category, button_filter)
    markup.add(button_search)
    markup.add(button_show_cart, button_favorite)
    markup.add(button_order)
    markup.add(button_help, button_support)

    return markup


def product_details_markup(cid, product_id, qty, for_cart=False):
    markup = InlineKeyboardMarkup()

    qty = int(qty)

    button_qty = InlineKeyboardButton(str(qty), callback_data='Nothing')
    button_plus = InlineKeyboardButton('➕', callback_data=f'product_details/qty_{product_id}_{qty + 1}')
    button_minus = InlineKeyboardButton('➖', callback_data=f'product_details/qty_{product_id}_{qty - 1}')
    button_cart = InlineKeyboardButton('اضافه کردن به سبد خرید 🛒', callback_data=f'product_details/add_cart_{product_id}_{qty}')

    button_remove_cart = InlineKeyboardButton('حذف از سبد خرید ❌', callback_data=f'product_details/remove_cart_{product_id}')

    button_order = InlineKeyboardButton('ثبت سفارش 📝', callback_data=f'product_details/buy_{product_id}_{qty}')

    button_favorite = InlineKeyboardButton('اضافه به مورد علاقه ها ♥️', callback_data=f'product_details/add_favorite_{product_id}')
    button_remove_favorite = InlineKeyboardButton('حذف از مورد علاقه ها ❌', callback_data=f'product_details/remove_favorite_{product_id}')

    button_cancel = InlineKeyboardButton('انصراف ✖️', callback_data='cancel')

    status, info = get_info_product(int(product_id))
    
    if not status:
        logging.warning(f'Error getting product {product_id} info: {info}')
        bot.send_message(cid, 'خطا در دریافت اطلاعات محصول ❌')  
        return 
    else:
        if info == None or len(info) == 0:
            bot.send_message(cid, 'همچین محصولی در انبار وجود ندارد ❌')
            return
            
    inv = info['INV']

    if int(product_id) in cart[cid]:
        if for_cart:
            markup.add(button_order)
        markup.add(button_remove_cart)
    else:
        if inv > 0:
            markup.add(button_plus, button_qty, button_minus)
            markup.add(button_cart)

    if int(product_id) in favorite[cid]:
        markup.add(button_remove_favorite)
    else:
        markup.add(button_favorite)

    markup.add(button_cancel)

    return markup


def show_cart_markup():
    markup = InlineKeyboardMarkup()

    button_product_list = InlineKeyboardButton('لیست محصولات سبد خرید 📝',callback_data='show_cart/product_list')
    button_buy_all = InlineKeyboardButton('خرید همه 🛒',callback_data='show_cart/buy_all')
    button_cancel = InlineKeyboardButton('انصراف ✖️',callback_data='cancel')

    markup.add(button_product_list)
    markup.add(button_buy_all)
    markup.add(button_cancel)

    return markup


def show_favorite_markup():
    markup = InlineKeyboardMarkup()

    button_product_list = InlineKeyboardButton('لیست محصولات علاقه مندی ها 📝',callback_data='show_favorite/product_list')
    button_cancel = InlineKeyboardButton('انصراف ✖️',callback_data='cancel')

    markup.add(button_product_list)
    markup.add(button_cancel)

    return markup


def show_cart_product_list_markup(cid):
    markup = InlineKeyboardMarkup()

    for product_id in cart[cid].keys():
        status, info = get_info_product(product_id)

        if status:
            if info is not None or len(info) != 0:
                name = info['NAME']

        markup.add(InlineKeyboardButton(name,callback_data=f'show_cart/product_list/product_details_{product_id}'))
    markup.add(InlineKeyboardButton('بازگشت 🔙', callback_data='show_cart/product_list/return'))
    return markup


def filter_products_markup(filter, query, range_min=None, range_max=None):
    markup = InlineKeyboardMarkup()

    products_list = []

    try:
        with mysql.connector.connect(**config) as conn:
            with conn.cursor(dictionary=True) as cur:
                if filter == 'range':
                    cur.execute(query, (range_min, range_max))
                else:
                    cur.execute(query)
                products_list = cur.fetchall()
    except Exception as e:
        logging.error(f'Filter popular error: {repr(e)}')

    if products_list:
        for product in products_list:
            product_id = product['PRODUCT_ID']
            name = product['NAME']

            markup.add(InlineKeyboardButton(name, callback_data=f'filter/{filter}/{product_id}'))
    
    markup.add(InlineKeyboardButton('بازگشت به منوی اصلی 🔙', callback_data=f'filter/{filter}/return'))

    return markup


def filter_popular_markup(products_list):
    markup = InlineKeyboardMarkup()

    for product_id in products_list:
        status, info = get_info_product(product_id)

        if status:
            if info is not None or len(info) != 0:
                name = info['NAME']

            markup.add(InlineKeyboardButton(name, callback_data=f'filter/popular/{product_id}'))

    markup.add(InlineKeyboardButton('بازگشت به منوی اصلی 🔙', callback_data='filter/popular/return'))

    return markup


def filter_search_cancel_markup(filter=None, for_filter=True):
    markup = InlineKeyboardMarkup()

    if for_filter:
        markup.add(InlineKeyboardButton('بازگشت به منوی اصلی 🔙', callback_data=f'filter/{filter}/return'))
    else:
        markup.add(InlineKeyboardButton('بازگشت به منوی اصلی 🔙', callback_data='search/return'))

    return markup


def search_products_markup(products):
    markup = InlineKeyboardMarkup()

    for product in products:
        name = product['NAME']
        product_id = product['PRODUCT_ID']
        markup.add(InlineKeyboardButton(name, callback_data=f'search/{product_id}'))
    
    markup.add(InlineKeyboardButton('بازکشت به منوی اصلی 🔙', callback_data='search_return'))

    return markup

# --------------------------------------- Callback query -------------------------------------------

@bot.callback_query_handler(func=lambda call: call.data.startswith('my_orders'))
def my_orders_callback_query(call):
    cid = call.message.chat.id
    data = call.data
    call_id = call.id

    if data == 'my_orders':
        try:
            with mysql.connector.connect(**config) as conn:
                with conn.cursor(dictionary=True) as cur:
                    cur.execute('SELECT * FROM orders WHERE USER_ID=%s', (cid,))
                    orders = cur.fetchall
        except Exception as e:
            bot.answer_callback_query(call_id,'خطا در دریافت سفارش ها ❌')
            logging.error(f'Getting orders error - Error: {repr(e)}')
            return
        
        number = 1

        text = ''

        for order in orders:
            order_id = order['ORDER_ID']

            try:
                with mysql.connector.connect(**config) as conn:
                    with conn.cursor(dictionary=True) as cur:
                        cur.execute('SELECT * FROM order_items WHERE ORDER_ID=%s', (order_id,))
                        product = cur.fetchall
            except Exception as e:
                bot.answer_callback_query(call_id,'خطا در دریافت سفارش ها ❌')
                logging.error(f'Getting orders error - Error: {repr(e)}')
                return
            
            product_id = product['PRODUCT_ID']
            qty = product['QUANTITY']

            status, info = get_info_product(int(product_id))

            if status in None or len(info) == 0:
                bot.answer_callback_query(call_id,'خطا در دریافت اطلاعات محصول ❌')
                return
            
            name = info['NAME']
            price = info['PRICE']
            discount = info['DISCOUNT']
            
            text += f'{number}) {name}\nتعداد:{qty}'

            if discount > 0:
                text += f'\nتخفیف:{discount}%'
                final_price = int(price) * (int(discount) / 100)

            final_price = final_price * int(qty)

            text+= f'\nقیمت نهایی: {final_price}'

            number+=1




@bot.callback_query_handler(func=lambda call: call.data.startswith('confirm'))
def confirm_callback_query(call):
    cid = call.message.chat.id
    data = call.data
    caption = call.message.caption

    _, second_part = data.split('/')

    line = caption.split('\n')[-1]
    cid_user = line.split(':')[-1]

    cid_user = int(cid_user)

    if second_part == 'yes':

        bot.send_message(cid_user, 'رسید واریزی شما تایید شد. محصول در حال آماده سازی برای ارسال است ✅')
    else:
        bot.send_message(cid_user, 'فیش واریزی شما نامعتبر است. ❌\nبرای بازپس گیری مبلغ واریز شده به پیوی ادمین پیام دهید: @M6Skiller01')

@bot.message_handler(func=lambda message: user_step.get(message.chat.id, '').startswith('edit_step2'))
def edit_product_edit_step2(message):
    cid= message.chat.id
    second_part = user_step[cid].split('/')[1]
    new_value = message.text.strip()
    product_id = user_step[cid].split('/')[2]

    product_id = int(product_id)

    if second_part == 'name':
        if len(new_value) > 100:
            bot.send_message(cid, 'نام محصول نباید بیشتر از 100 کاراکتر باشد ❌')
            user_step[cid] = None
            return
        
        status = update_product_info(second_part, new_value, product_id)

        if status:
            bot.send_message(cid, f'نام محصول با موفقیت تغییر کرد ✅\nنام جدید: {new_value}')
        else:
            bot.send_message(cid, 'خطا در تغییر نام محصول ❌')

        user_step[cid] = None

    elif second_part == 'desc':
        if len(new_value) > 255:
            bot.send_message(cid, 'توضیحات محصول نباید بیشتر از 255 کاراکتر باشد ❌')
            user_step[cid] = None
            return
        
        status = update_product_info(second_part, new_value, product_id)

        if status:
            bot.send_message(cid, f'توضیحات محصول با موفقیت تغییر کرد ✅\nتوضیحات جدید: {new_value}')
        else:
            bot.send_message(cid, 'خطا در تغییر توضیحات محصول ❌')

        user_step[cid] = None

    elif second_part == 'price':
        if not new_value.isdigit():
            bot.send_message(cid, 'قیمت محصول باید تنها عدد باشد ❌')
            user_step[cid] = None
            return
        
        new_value = int(new_value)
        
        if new_value <= 0:
            bot.send_message(cid, 'قیمت محصول نمی تواند منفی باشد ❌')
            user_step[cid] = None
            return
        
        status = update_product_info(second_part, new_value, product_id)

        if status:
            bot.send_message(cid, f'قیمت محصول با موفقیت تغییر کرد ✅\nقیمت جدید: {new_value}')
        else:
            bot.send_message(cid, 'خطا در تغییر قیمت محصول ❌')

        user_step[cid] = None

    elif second_part == 'inv':

        if not new_value.isdigit():
            bot.send_message(cid, 'موجودی محصول باید تنها عدد باشد ❌')
            user_step[cid] = None
            return
        
        new_value = int(new_value)

        if new_value <= 0:
            bot.send_message(cid, 'موجودی محصول نمی تواند منفی باشد ❌')
            user_step[cid] = None
            return
        
        status = update_product_info(second_part, new_value, product_id)

        if status:
            bot.send_message(cid, f'موجودی محصول با موفقیت تغییر کرد ✅\nموجودی جدید: {new_value}')
        else:
            bot.send_message(cid, 'خطا در تغییر موجودی محصول ❌')

        user_step[cid] = None

    elif second_part == 'discount':
        if not new_value.isdigit():
            bot.send_message(cid, 'تخفیف محصول باید تنها عدد باشد ❌')
            user_step[cid] = None
            return

        new_value = int(new_value)
        
        if not 0 <= new_value <= 100:
            bot.send_message(cid, 'تخفیف باید بین 0 تا 100 باشد ❌')
            user_step[cid] = None
            return
        
        status = update_product_info(second_part, new_value, product_id)

        if status:
            bot.send_message(cid, f'تخفیف محصول با موفقیت تغییر کرد ✅\nنحفیف جدید: {new_value}')
        else:
            bot.send_message(cid, 'خطا در تغییر تخفیف محصول ❌')

        user_step[cid] = None

    elif second_part == 'category':
        
        if not new_value.isdigit():
            bot.send_message(cid, 'دسته بندی محصول باید تنها عدد باشد ❌')
            user_step[cid] = None
            return
        
        if int(new_value) not in range(1,6):
            bot.send_message(cid, 'دسته بندی باید بین 1 تا 5 باشد ❌')
            user_step[cid] = None
            return
        
        new_value = int(new_value)
        
        status = update_product_info(second_part, new_value, product_id)
        if status:
            bot.send_message(cid, f'دسته بندی محصول با موفقیت تغییر کرد ✅\nدسته بندی جدید: {new_value}')
        else:
            bot.send_message(cid, 'خطا در تغییر دسته بندی محصول ❌')
        
        user_step[cid] = None



@bot.callback_query_handler(func=lambda call: call.data.startswith('edit'))
def callback_query_edit_product(call):
    data = call.data
    cid = call.message.chat.id

    parts = data.split('_')

    second_part = parts[1]
    product_id = parts[2]

    if second_part == 'name':
        bot.send_message(cid, 'نام جدید محصول را وارد کنید:')
        user_step[cid] = f'edit_step2/name/{product_id}'
    elif second_part == 'desc':
        bot.send_message(cid, 'توضیحات جدید محصول را وارد کنید:')
        user_step[cid] = f'edit_step2/desc/{product_id}'
    elif second_part == 'price':
        bot.send_message(cid, 'قیمت جدید محصول را وارد کنید:')
        user_step[cid] = f'edit_step2/price/{product_id}'
    elif second_part == 'inv':
        bot.send_message(cid, 'موجودی جدید محصول را وارد کنید:')
        user_step[cid] = f'edit_step2/inv/{product_id}'
    elif second_part == 'dis':
        bot.send_message(cid, 'تخفیف جدید محصول را وارد کنید (0-100):')
        user_step[cid] = f'edit_step2/discount/{product_id}'
    elif second_part == 'cat':
        bot.send_message(cid, 'دسته بندی جدید محصول را وارد کنید (1-5):')
        user_step[cid] = f'edit_step2/category/{product_id}'
    elif second_part == 'photo':
        bot.send_message(cid, 'عکس جدید را ارسال کنید:')
        user_step[cid] = f'edit_step2/photo_id/{product_id}'


@bot.message_handler(func=lambda message: user_step.get(message.chat.id, '') == 'search')
def handle_search(message):
    cid = message.chat.id
    mid = data_saver.get(cid)
    text = message.text

    query = 'SELECT * FROM products WHERE NAME LIKE %s OR DESCRIPTION LIKE %s LIMIT 10'

    try:
        with mysql.connector.connect(**config) as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(query, (f'%{text}%', f'%{text}%'))
                products = cur.fetchall()
    except Exception as e:
        logging.error(f"Get product's informations in search handler - Error: {repr(e)}")
        try:
            bot.delete_message(cid, mid)
        except:
            pass
        bot.send_message(cid, 'خطا در جستجوی محصول ❌ لطفاً مجدداً جستجو کنید 🔍:', reply_markup=filter_search_cancel_markup(for_filter=False))
        return
    
    if products is None or len(products) == 0:
        try:
            bot.delete_message(cid, mid)
        except:
            pass
        bot.send_message(cid, 'محصول مورد نظر یافت نشد 🤔 لطفاً مجدداً تلاش کنید 🔍:', reply_markup=filter_search_cancel_markup(for_filter=False))
        return
    
    try:
        bot.delete_message(cid, mid)
    except:
        pass

    bot.send_message(cid, 'جستجوی مورد نظر موفق بود ✅', reply_markup=search_products_markup(products))
    user_step[cid] = None
    data_saver[cid] = None

    


@bot.callback_query_handler(func=lambda call: call.data.startswith('search'))
def callback_query_search(call):
    data = call.data
    cid = call.message.chat.id
    mid = call.message.message_id
    call_id = call.id

    if data == 'search':
        bot.answer_callback_query(call_id, 'جستجو 🔍')
        bot.edit_message_text('لطفاً محصول مورد نظر را جستجو کنید 🔍:', cid, mid, reply_markup=filter_search_cancel_markup(for_filter=False))
        user_step[cid] = 'search'
        data_saver[cid] = mid

    else:
        parts = data.split('/')

        if len(parts) == 2:
            second_part = parts[-1]
            if second_part.startswith('return'):
                text = """
👋 سلام! به Penora خوش اومدی! 🎉
اینجا فروشگاه تخصصی لوازم تحریر، طراحی، نقاشی و لوازم اداریه.
هر چی برای خلاقیت و کار نیاز داری اینجاست! ✏️🎨📚

برای دیدن دستورات، از /help استفاده کن.
"""
                bot.edit_message_text(text, cid, mid, reply_markup=start_markup())

            else:
                product_id = second_part

                status, info = get_info_product(int(product_id))

                if not status:
                    bot.answer_callback_query(call_id, 'خطا در گرفتن اطلاعات محصول ❌')
                    return
                
                if info is None:
                    bot.send_message(cid, 'چنین محصولی در انبار موجود نیست ❌')
                    return
                
                name = info['NAME']
                desc = info['DESCRIPTION']
                price = info['PRICE']
                inv = info['INV']
                discount = info['DISCOUNT']
                photo_id = info['PHOTO_ID']

                caption = caption_product(name, desc, price, inv, discount, product_id, cid)
                callback_query_cancel(call)
                bot.send_photo(cid, photo_id, caption, reply_markup=product_details_markup(cid, product_id, 1))


@bot.message_handler(func=lambda message: user_step.get(message.chat.id, '') == 'range')
def handle_range(message):
    cid = message.chat.id
    try:
        first_number, second_number = message.text.strip().split('-')

        first_number = int(first_number)
        second_number = int(second_number)  # ---> برای اینکه ببینیم واقعا عدد هست یا نه اگر نبود خطا بده بره تو اکسپت

        if first_number > second_number:
            range_max = first_number
            range_min = second_number
        else:
            range_max = second_number
            range_min = first_number

        query = "SELECT * FROM products WHERE PRICE BETWEEN %s AND %s ORDER BY PRICE ASC"
        mid = data_saver.get(cid)
        bot.edit_message_text(f'مرتب سازی محصولات در بازه {range_min} تا {range_max} 💵', cid, mid,
                         reply_markup=filter_products_markup('range', query, range_min, range_max))
        user_step[cid] = None
        data_saver[cid] = None
    except:
        bot.edit_message_text('فرمت وارد شده نادرست است ❌ لطفاً بازه ی قیمتی را به فرمت زیر به عدد انگلیسی وارد کنید 👇\n10000-50000',
                              cid, mid, reply_markup=filter_search_cancel_markup('range'))



@bot.callback_query_handler(func=lambda call: call.data.startswith('filter'))
def callback_query_filter(call):
    data = call.data
    cid = call.message.chat.id
    mid = call.message.message_id
    call_id = call.id

    if data == 'filter':
        text = '💠 برای مرتب سازی محصولات، یکی از گزینه های زیر را انتخاب کنید 👇'
        bot.answer_callback_query(call_id, 'مرتب سازی 🧾')
        bot.edit_message_text(text, cid, mid, reply_markup=filter_markup())


    else:
        parts = data.split('/')

        if len(parts) == 2:
            second_part = parts[-1]

            filter_names = {
                'highest' : 'گران ترین ⬆️',
                'lowest' : 'ارزان ترین ⬇️',
                'discount' : 'تخفیف‌ دار 🔥',
                'newest' : 'جدید ترین 🆕',
                'range' : 'بازه ی قیمتی 💵'
            }
            
            if second_part not in ['range','popular','return']:
                if second_part.startswith('highest'):
                    bot.answer_callback_query(call_id, 'گران ترین ⬆️')
                    query = 'SELECT * FROM products ORDER BY PRICE DESC'

                elif second_part.startswith('lowest'):
                    bot.answer_callback_query(call_id, 'ارزان ترین ⬇️')
                    query = 'SELECT * FROM products ORDER BY PRICE ASC'

                elif second_part.startswith('discount'):
                    bot.answer_callback_query(call_id, 'تخفیف‌ دار 🔥')
                    query = 'SELECT * FROM products WHERE DISCOUNT > 0 ORDER BY DISCOUNT DESC'

                elif second_part.startswith('newest'):
                    bot.answer_callback_query(call_id, 'جدید ترین 🆕')
                    query = 'SELECT * FROM products ORDER BY PRODUCT_ID DESC'

                bot.edit_message_text(f'مرتب سازی محصولات بر اساس: {filter_names[second_part]}',cid, mid, reply_markup=filter_products_markup(second_part, query))

            if second_part.startswith('range'):
                callback_query_cancel(call)
                bot.answer_callback_query(call_id, 'بازه ی قیمتی 💵')
                bot.send_message(cid, '''
لطفاً حداقل تا حداکثر بازه ی قیمتی را به عدد انگلیسی با فرمت زیر وارد کنید 👇
10000-50000''', reply_markup=filter_search_cancel_markup('range'))
                    
                user_step[cid] = 'range'
                data_saver[cid] = mid


            if second_part.startswith('popular'):
                
                items = list(score_products.items())
                filtered_products = sorted(items, key=lambda product: product[1], reverse=True)

                product_list = []

                for i in range((min(len(filtered_products), 5))):
                    product_id, _ = filtered_products[i]
                    product_list.append(product_id)

                bot.edit_message_text(f'مرتب سازی محصولات بر اساس: محبوب ترین ⭐', cid, mid, reply_markup=filter_popular_markup(product_list))


            elif second_part.startswith('return'):

                text = """
👋 سلام! به Penora خوش اومدی! 🎉
اینجا فروشگاه تخصصی لوازم تحریر، طراحی، نقاشی و لوازم اداریه.
هر چی برای خلاقیت و کار نیاز داری اینجاست! ✏️🎨📚

برای دیدن دستورات، از /help استفاده کن.
"""

                bot.edit_message_text(text, cid, mid, reply_markup=start_markup())

        elif len(parts) == 3:
            _, _, product_id = parts

            if product_id.startswith('return'):
                
                text = """
👋 سلام! به Penora خوش اومدی! 🎉
اینجا فروشگاه تخصصی لوازم تحریر، طراحی، نقاشی و لوازم اداریه.
هر چی برای خلاقیت و کار نیاز داری اینجاست! ✏️🎨📚

برای دیدن دستورات، از /help استفاده کن.
"""

                bot.edit_message_text(text, cid, mid, reply_markup=start_markup())

            else:
                status, info = get_info_product(product_id)

                if status:
                    if info != None or len(info) != 0:
                        name = info['NAME']
                        desc = info['DESCRIPTION']
                        price = info['PRICE']
                        inv = info['INV']
                        discount = info['DISCOUNT']
                        photo_id = info['PHOTO_ID']

                    caption = caption_product(name, desc, price, inv, discount, product_id, cid)

                    bot.send_photo(cid, photo_id, caption, reply_markup=product_details_markup(cid, product_id, 1))



@bot.callback_query_handler(func=lambda call: call.data.startswith('category'))
def callback_query_category(call):
    data = call.data
    cid = call.message.chat.id
    mid = call.message.message_id
    call_id = call.id

    if data == 'category':
        bot.answer_callback_query(call_id, 'دسته بندی ها 📦')
        bot.edit_message_text('💠 لطفاً یکی از دسته بندی های زیر را انتخاب کنید 👇', cid, mid, reply_markup=category_markup())

    elif len(data.split('/')) == 2:
        second_part = data.split('/')[-1]
    
        if second_part in categories:

            category = categories[second_part]
            bot.answer_callback_query(call_id, f'دسته بندی شماره ی {second_part}')
            text = f"📦 محصولات دسته: {category}\n\n👇 لطفاً یک محصول را انتخاب کنید:"
            bot.edit_message_text(text, cid, mid,reply_markup=category_products_markup(second_part, call_id))

        elif second_part == 'return':

            bot.answer_callback_query(call_id, 'بازگشت 🔙')

            text = """
👋 سلام! به Penora خوش اومدی! 🎉
اینجا فروشگاه تخصصی لوازم تحریر، طراحی، نقاشی و لوازم اداریه.
هر چی برای خلاقیت و کار نیاز داری اینجاست! ✏️🎨📚

برای دیدن دستورات، از /help استفاده کن.
"""
            bot.edit_message_text(text, cid, mid, reply_markup=start_markup())

        
    elif len(data.split('/')) == 3:
        if data.split('/')[-1] == 'return':
            bot.answer_callback_query(call_id, 'بازگشت به منوی اصلی 🔙')

            text = """
👋 سلام! به Penora خوش اومدی! 🎉
اینجا فروشگاه تخصصی لوازم تحریر، طراحی، نقاشی و لوازم اداریه.
هر چی برای خلاقیت و کار نیاز داری اینجاست! ✏️🎨📚

برای دیدن دستورات، از /help استفاده کن.
"""

            bot.edit_message_text(text, cid, mid, reply_markup=start_markup())

        else:
            _, _, product_id = data.split('/')

            status, info = get_info_product(int(product_id))

            if not status:
                bot.send_message(cid, f'خطا در دریافت اطلاعات محصول ❌')
                return
        
            name = info['NAME']
            desc = info['DESCRIPTION']
            price = info['PRICE']
            inv = info['INV']
            discount = info['DISCOUNT']
            photo_id = info['PHOTO_ID']
            caption = caption_product(name, desc, price, inv, discount, product_id, cid)
            
            bot.answer_callback_query(call_id, 'جزئیات محصول 🛍️')
            callback_query_cancel(call)
            bot.send_photo(cid, photo_id, caption, reply_markup=product_details_markup(cid, int(product_id), 1))
    

def address_markup():
    markup = InlineKeyboardMarkup()

    markup.add(InlineKeyboardButton('ثبت ✅', callback_data='order/address/ok'))
    markup.add(InlineKeyboardButton('ویرایش 🔁', callback_data='order/address/edit'))
    markup.add(InlineKeyboardButton('بازگشت به منوی اصلی 🔙', callback_data='order/address/return'))

    return markup

def postal_markup():
    markup = InlineKeyboardMarkup()

    markup.add(InlineKeyboardButton('ثبت ✅', callback_data='order/postal/ok'))
    markup.add(InlineKeyboardButton('ویرایش 🔁', callback_data='order/postal/edit'))
    markup.add(InlineKeyboardButton('بازگشت به منوی اصلی 🔙', callback_data='order/postal/return'))

    return markup

@bot.message_handler(func=lambda message: user_step.get(message.chat.id, '') == 'inputing_address')
def input_address(message):
    cid = message.chat.id

    address = message.text
    
    address_saver[cid] = address
    bot.send_message(cid, f'''
آدرس شما ثبت شد ✅
آدرس فعلی: {address}''', reply_markup=address_markup())
        
    user_step[cid] = None


@bot.message_handler(func=lambda message: user_step.get(message.chat.id, '') == 'inputing_postal')
def input_postal(message):
    cid = message.chat.id

    postal = message.text.strip()

    if not postal.isdigit():
        bot.send_message('کد پستی باید یک عدد 10 رقمی باشد ❌. لطفا دوباره امتحان کنید 👇:')
        return
    
    if not len(postal) == 10:
        bot.send_message('کد پستی باید یک عدد 10 رقمی باشد ❌. لطفا دوباره امتحان کنید 👇:')
        return
    
    postal_saver[cid] = postal
    
    bot.send_message(cid, f'''
کد پستی شما ثبت شد ✅
کد پستی فعلی: {postal}''', reply_markup=postal_markup())
    
    user_step[cid] = None


def order_markup(product_id):
    markup = InlineKeyboardMarkup()

    markup.add(InlineKeyboardButton('سفارش 🛍️', callback_data=f'buy/{product_id}'))
    markup.add(InlineKeyboardButton('بازگشت به منوی اصلی 🔙', callback_data=f'buy/return'))


@bot.callback_query_handler(func=lambda call: call.data.startswith('buy'))
def order_handler(call):
    cid = call.message.chat.id
    data = call.data

    _, second_part = data.split('/')

    if second_part == 'return':

        text = """
👋 سلام! به Penora خوش اومدی! 🎉
اینجا فروشگاه تخصصی لوازم تحریر، طراحی، نقاشی و لوازم اداریه.
هر چی برای خلاقیت و کار نیاز داری اینجاست! ✏️🎨📚

برای دیدن دستورات، از /help استفاده کن.
"""

        bot.send_message(cid, text, reply_markup=start_markup())

    else:
        product_id = second_part
        qty = data_saver[cid]['qty']

        try:
            with mysql.connector.connect(**config) as conn:
                with conn.cursor() as cur:
                    query = 'INSERT INTO order (USER_ID, ADDRESS, POSTAL_CODE) VALUES (%s, %s, %s)'
                    address = address_saver[cid]
                    postal = postal_saver[cid]
                    
                    cur.execute(query, (cid, address, postal))
                    conn.commit()

                    order_id = cur.lastrowid

                    query = 'INSERT INTO order_items (ORDER_ID, PRODUCT_ID, QUANTITY) VALUES (%s,%s,%s)'

                    cur.execute(query, (order_id, product_id, qty))

                    conn.commit()
        except Exception as e:
            bot.send_message(cid, 'خطا در آماده سازی سفارش ❌')
            logging.error(f'Order receipt Error - Error: {e}')
            return
        
        status, info = get_info_product(int(product_id))

        if status is False or len(info) == 0:
            bot.send_message(cid, 'خطا در دریافت اطلاعات محصول ❌')
            return
        
        price = info['PRICE']
        discount = info['DISCOUNT']

        final_price = int(price) / (int(discount) / 100)

        final_price = final_price * int(qty)

        bot.send_message(f'''
لطفاً مبلغ واریزی را به کارت زیر واریز کنید:
مبلغ: {final_price}
6104-3378-5975-4724\nمهیار مصطفی لو''')
        
        user_step[cid] = 'send_receipt'

        data_saver[cid] = {'final_price': final_price}


@bot.callback_query_handler(func=lambda call: call.data.startswith('order'))
def address_query_handler(call):
    data = call.data
    cid = call.message.chat.id
    call_id = call.id

    _, second_part, third_part = data.split('/')

    address = data_saver[cid]

    if second_part == 'address':
        if third_part == 'ok':
            address_saver[cid] = address

            bot.send_message('لطفاً کد پستی خود را وارد کنید 👇:')

            user_step[cid] = 'inputing_postal'

        elif third_part == 'edit':
            bot.send_message('لطفاً آدرس جدید خود را وارد نمایید 👇:')
            user_step[cid] = 'inputing_address'

        elif third_part == 'return':

            text = """
👋 سلام! به Penora خوش اومدی! 🎉
اینجا فروشگاه تخصصی لوازم تحریر، طراحی، نقاشی و لوازم اداریه.
هر چی برای خلاقیت و کار نیاز داری اینجاست! ✏️🎨📚

برای دیدن دستورات، از /help استفاده کن.
"""

            bot.send_message(cid, text, reply_markup=start_markup())

    elif second_part == 'postal':
        if third_part == 'ok':
            product_id = data_saver[cid]['product_id']
            qty = data_saver[cid]['qty']

            status, info = get_info_product(int(product_id))

            if status is False:
                bot.answer_callback_query(call_id, 'خطا در دریافت اطلاعات محصول ❌')
                return
            
            name = info['NAME']
            price = info['PRICE']
            discount = info['DISCOUNT']

            m = f'''
فیش سفارش 🛒

💠 {name}
قیمت واحد: {price}
تعداد: {qty}
'''
            if discount > 0:
                final_price = int(price) * (1- (int(discount) / 100))
                text += f'تخفیف: {discount}%\nقیمت نهایی: {final_price}'

            bot.send_message(cid, m, reply_markup=order_markup(product_id))

        elif third_part == 'edit':
            bot.send_message('لطفاً کد پستی جدید را وارد نمایید 👇:')
            user_step[cid] = 'inputing_postal'

        elif third_part == 'return':
            bot.send_message(cid, text, reply_markup=start_markup())
        

@bot.callback_query_handler(func=lambda call: call.data.startswith('product_details'))
def callback_query_product_details(call):
    data = call.data
    cid = call.message.chat.id
    mid = call.message.message_id
    call_id = call.id

    product_details = data.split('/')[-1]

    if product_details.startswith('qty'):
        _, product_id, new_qty = product_details.split('_')
        product_id = int(product_id)
        new_qty = int(new_qty)

        status, info = get_info_product(product_id)
        if not status:
            return
        inv = info['INV']

        if new_qty == 0:
            bot.answer_callback_query(call_id, '')
            return
        if new_qty > inv:
            bot.answer_callback_query(call_id, f'بیشتر از {inv} عدد از این محصول در انبار موجود نیست ❌')
            return
        
        new_markup = product_details_markup(cid, product_id, new_qty)
        try:
            bot.edit_message_reply_markup(cid, mid, reply_markup=new_markup)
        except:
            pass


    elif product_details.startswith('add_cart'):

        _, _, product_id, qty = product_details.split('_')

        if int(product_id) not in cart[cid]:
            cart[cid].setdefault(int(product_id), 0)
            cart[cid][int(product_id)] = int(qty)

        bot.answer_callback_query(call_id, 'اضافه کردن محصول به سبد خرید ➕')
        bot.edit_message_reply_markup(cid, mid, reply_markup=product_details_markup(cid, int(product_id), 1))
        bot.send_message(cid, 'محصول با موفقیت به سبد خرید اضافه شد. ✅')


    elif product_details.startswith('remove_cart'):

        _, _, product_id = product_details.split('_')

        if int(product_id) in cart[cid]:
            cart[cid].pop(int(product_id))

        bot.answer_callback_query(call_id, 'حذف محصول از سبد خرید ❌')
        bot.edit_message_reply_markup(cid, mid, reply_markup=product_details_markup(cid, int(product_id), 1))
        bot.send_message(cid, 'محصول از سبد خرید حذف شد. 🗑️')
 

    elif product_details.startswith('buy'):
        if address_saver[cid]:
            address = address_saver[cid]

            bot.send_message(cid, f'''
آیا با همین آدرس ادامه می دهید؟
آدرس فعلی: {address}''',reply_markup=address_markup())
            
        else:
            bot.send_message(cid, 'لطفاً آدرس خود را درست و دقیق وارد نمایید 👇:')
            user_step[cid] = 'inputing_address'

        _, product_id, qty = product_details.split('_')
        data_saver[cid] = {'product_id' : product_id, 'qty': qty}


    elif product_details.startswith('add_favorite'):

        _, _, product_id = product_details.split('_')

        if int(product_id) not in favorite[cid]:
            favorite[cid].append(int(product_id))

            score_products.setdefault(int(product_id), 0)
            score_products[int(product_id)] += 1

        bot.answer_callback_query(call_id, 'اضافه کردن محصول به مورد علاقه ها ➕')
        bot.edit_message_reply_markup(cid, mid, reply_markup=product_details_markup(cid, int(product_id), 1))


    elif product_details.startswith('remove_favorite'):

        _, _, product_id = product_details.split('_')

        if int(product_id) in favorite[cid]:
            favorite[cid].remove(int(product_id))

        bot.answer_callback_query(call_id, 'حذف محصول به مورد علاقه ها ❌')
        bot.edit_message_reply_markup(cid, mid, reply_markup=product_details_markup(cid, int(product_id), 1))



@bot.callback_query_handler(func=lambda call: call.data == 'cancel')
def callback_query_cancel(call):
    cid = call.message.chat.id
    mid = call.message.message_id

    bot.answer_callback_query(call.id, 'انصراف ✖️')
    bot.edit_message_reply_markup(cid, mid, reply_markup=None)

    try:
        bot.delete_message(cid, mid)
    except Exception as e:
        logging.error(f'Callback Query Canceling Error: {repr(e)}')


@bot.callback_query_handler(func= lambda call: call.data.startswith('show_cart'))
def callback_query_show_cart(call):
    data = call.data
    cid = call.message.chat.id
    mid = call.message.message_id
    call_id = call.id

    if data == 'show_cart':

        if cid in admins_list:
            bot.send_message(cid, 'ادمین ها به سبد خرید دسترسی ندارند. ❌')
            return
        
        if len(cart[cid]) == 0:
            bot.send_message(cid, 'در سبد خرید شما هیچ محصولی وجود ندارد. 🤔')
            return

        text = '───── سبد خرید 🛒 ─────\n\n'
        number = 1
        result = 0

        for product_id, qty in cart[cid].items():
            status, info = get_info_product(product_id)
            if not status:
                bot.send_message(cid, 'خطا در دریافت اطلاعات محصول ❌')
                return
                
            name = info['NAME']
            desc = info['DESCRIPTION']
            price = info['PRICE']
            sum_price = price * qty
            discount = info['DISCOUNT']

            text += f"""{number}) {name}\n◾ {desc}\nتعداد: {qty}"""

            if discount != 0:
                final_price = round(sum_price * (1 - (discount / 100)))
                text += f'''\n💰 قیمت قبلی: {sum_price:,} تومان\n🔥 تخفیف: %{discount}\n✅ قیمت نهایی: {final_price:,} تومان\n\n'''
                    
            else:
                final_price = sum_price
                text += f'\n💰 قیمت: {final_price:,} تومان\n\n'

            result += final_price
            number += 1

        text += f'✅ قیمت نهایی: {result:,}'
        bot.send_message(cid, text, reply_markup=show_cart_markup())

    else:

        parts = data.split('/')

        if len(parts) == 2:

            second_part = parts[1]

            if second_part.startswith('product_list'):

                bot.answer_callback_query(call_id, 'لیست محصولات سبد خرید 🛒')
                bot.edit_message_reply_markup(cid, mid, reply_markup=show_cart_product_list_markup(cid))

            elif second_part == 'buy_all':
                bot.send_message(cid, 'این بخش درحال توسعه است. ✅')

        elif len(parts) == 3:
            third_part = parts[2]
            if third_part.startswith('product_details'):
                _, _, product_id = third_part.split('_')
                status, info = get_info_product(int(product_id))
                
                if not status:
                    bot.send_message(cid, 'خطا در دریافت اطلاعات محصول ❌')

                if info is None:
                    bot.send_message(cid, 'چنین محصولی در انبار نگهداری نمی شود. ❌')
                    return
                
                name = info['NAME']
                desc = info['DESCRIPTION']
                price = info['PRICE']
                inv = info['INV']
                discount = info['DISCOUNT']
                photo_id = info['PHOTO_ID']

                caption = caption_product(name, desc, price, inv, discount, product_id, cid)

                bot.answer_callback_query(call_id, 'جزئیات محصول 🛍️')
                callback_query_cancel(call)
                bot.send_photo(cid, photo_id, caption,reply_markup=product_details_markup(cid, int(product_id), 1, for_cart=True))

            elif third_part.startswith('return'):

                bot.answer_callback_query(call_id, 'بازگشت 🔙')
                bot.edit_message_reply_markup(cid, mid , reply_markup=show_cart_markup())



@bot.callback_query_handler(func= lambda call: call.data.startswith('show_favorite'))
def callback_query_show_cart(call):
    data = call.data
    cid = call.message.chat.id
    mid = call.message.message_id
    call_id = call.id

    if data == 'show_cart':
        text = '───── علاقه مندی ها ♥️ ─────\n\n'
        number = 1

        for product_id in favorite[cid]:
            status, info = get_info_product(product_id)
            if not status:
                bot.send_message(cid, 'خطا در دریافت اطلاعات محصول ❌')
                return
                
            name = info['NAME']
            desc = info['DESCRIPTION']
            price = info['PRICE']
            discount = info['DISCOUNT']

            text += f"""{number}) {name}\n◾ {desc}"""

            if discount != 0:
                final_price = round(price * (1 - (discount / 100)))
                text += f'''\n💰 قیمت قبلی: {price:,} تومان\n🔥 تخفیف: %{discount}\n✅ قیمت نهایی: {final_price:,} تومان\n\n'''
                    
            else:
                final_price = price
                text += f'\n💰 قیمت: {final_price:,} تومان\n\n'

            number += 1

        bot.send_message(cid, text, reply_markup=show_favorite_markup())

    else:

        parts = data.split('/')

        if len(parts) == 2:

            second_part = parts[1]

            if second_part.startswith('product_list'):

                bot.answer_callback_query(call_id, 'لیست محصولات سبد خرید 🛒')
                bot.edit_message_reply_markup(cid, mid, reply_markup=show_cart_product_list_markup(cid))


        elif len(parts) == 3:
            third_part = parts[2]
            if third_part.startswith('product_details'):
                _, _, product_id = third_part.split('_')
                status, info = get_info_product(int(product_id))
                
                if not status:
                    bot.send_message(cid, 'خطا در دریافت اطلاعات محصول ❌')

                if info is None:
                    bot.send_message(cid, 'چنین محصولی در انبار نگهداری نمی شود. ❌')
                    return
                
                name = info['NAME']
                desc = info['DESCRIPTION']
                price = info['PRICE']
                inv = info['INV']
                discount = info['DISCOUNT']
                photo_id = info['PHOTO_ID']

                caption = caption_product(name, desc, price, inv, discount, product_id, cid)

                bot.answer_callback_query(call_id, 'جزئیات محصول 🛍️')
                callback_query_cancel(call)
                bot.send_photo(cid, photo_id, caption,reply_markup=product_details_markup(cid, int(product_id), 1, for_cart=True))

            elif third_part.startswith('return'):

                bot.answer_callback_query(call_id, 'بازگشت 🔙')
                bot.edit_message_reply_markup(cid, mid , reply_markup=show_cart_markup())



@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    data = call.data
    cid = call.message.chat.id
    first_name = call.message.chat.first_name
    mid = call.message.message_id

    user_info = f'{first_name} [{cid}]'
    content = f'New Callback Received - Callback Data: {data}, Message ID: {mid}'
    log = f'{user_info}: {content}'
    print(log)
    logging.info(log)


# --------------------------------------- Final -------------------------------------------


@bot.message_handler(func=lambda message: True)
def default_message(message):
    if message.content_type == 'text':
        bot.reply_to(
            message,
            f'''\n🤔 متوجه نشدم چی گفتی!\n🔤 پیام: "{message.text}"\n\nبرای شروع دوباره از دستور /start یا /help زیر استفاده کن👇\n''')
    elif message.content_type == 'photo':
        if message.caption:
            bot.reply_to(message,
            f'''\n🤔 متوجه نشدم چی گفتی!\n🔤 پیام: "{message.caption}"\n\nبرای شروع دوباره از دستور /start یا /help زیر استفاده کن👇\n''' )
        else:
            bot.reply_to(message,
            f'''\n🤔 متوجه نشدم چی گفتی!\n🔤 پیام: "Photo"\n\nبرای شروع دوباره از دستور /start یا /help زیر استفاده کن👇\n''')



bot.infinity_polling()