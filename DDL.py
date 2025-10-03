import mysql.connector
from Config import config, db_name

def create_db(db_name):
    conn = mysql.connector.connect(user=config['user'],password=config['password'],host=config['host'])
    cur = conn.cursor()
    cur.execute(f'DROP DATABASE IF EXISTS {db_name}')
    cur.execute(f'CREATE DATABASE IF NOT EXISTS {db_name}')
    cur.close()
    conn.close()
    print(f'{db_name} database has created.')

def users():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute('''CREATE TABLE users(
                CID                 BIGINT PRIMARY KEY,
                NAME                VARCHAR(100) NOT NULL,
                USERNAME            VARCHAR(100),
                JOIN_AT             DATETIME NOT NULL,
                LAST_ACTIVE_AT      DATETIME NOT NULL
                );''')
    conn.commit()
    cur.close()
    conn.close()
    print(f'Users table has created.')


def products():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute('''CREATE TABLE products(
                PRODUCT_ID          INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                NAME                VARCHAR(100) NOT NULL,
                DESCRIPTION         TEXT,
                PRICE               BIGINT NOT NULL,
                INV                 INT UNSIGNED NOT NULL,
                DISCOUNT            TINYINT DEFAULT 0,
                CATEGORY            VARCHAR(100) NOT NULL,
                CREATE_AT           DATETIME DEFAULT CURRENT_TIMESTAMP,
                UPDATE_AT           DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                PHOTO_ID            VARCHAR(255) NOT NULL
                );''')
    conn.commit()
    cur.close()
    conn.close()
    print(f'Products table has created.')


def orders():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute('''CREATE TABLE orders(
                ORDER_ID        INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                USER_ID         BIGINT,
                ADDRESS         TEXT NOT NULL,
                POSTAL_CODE     VARCHAR(10) NOT NULL,
                CREATE_AT       DATETIME DEFAULT CURRENT_TIMESTAMP
                FOREIGN KEY (USER_ID) REFERENCES users(CID)
                );''')
    conn.commit()
    cur.close()
    conn.close()
    print(f'Orders table has created.')


def order_items():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute('''CREATE TABLE order_items(
                ORDER_ID        INT UNSIGNED,
                PRODUCT_ID      INT UNSIGNED,
                QUANTITY        INT UNSIGNED NOT NULL,
                PRIMARY KEY     (ORDER_ID, PRODUCT_ID),
                FOREIGN KEY (PRODUCT_ID) REFERENCES products(PRODUCT_ID),
                FOREIGN KEY (ORDER_ID) REFERENCES orders(ORDER_ID)
                );''')
    conn.commit()
    cur.close()
    conn.close()
    print(f'Order_items table has created.')



if __name__ == '__main__':
    create_db(db_name)
    users()
    products()
    orders()
    order_items()