import os

API_TOKEN = os.environ.get('token','7560056853:AAEoxDm46KLkkxKBpcdClsSAkFtNi028xPc')

admins = os.environ.get('admins','229697988')
admins_list = [int(admin.strip()) for admin in admins.split(',')]
developer_cid = os.environ.get('d_cid', 229697988)

db_name = os.environ.get('db_name', 'Store')

config = {
    'user': os.environ.get('user', 'root'),
    'password': os.environ.get('password', 'password'),
    'host': os.environ.get('host', 'localhost'),
    'database' : db_name
}