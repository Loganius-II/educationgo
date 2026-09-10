import json
import mail
from threading import Thread
from time import sleep

with open('users.json', 'r', encoding='utf-8',) as f:
    users: dict = json.load(f)

def write():
    with open('users.json', 'w', encoding='utf-8') as f:
        json.dump(users, f, indent=4, ensure_ascii=False)

def get_contacts(username):
    try:
        return users[username]['contacts']
    except KeyError:
        return None

def get_messages(username, name) -> list[dict]:
    return users[username]['messages'][name]

def new_chat(username, sending_to):
    #contacts: dict = users[username]['contacts']
    contacts: dict = get_contacts(username)
    contacts[sending_to] = "New chat"
    users[username]['messages'][sending_to] = list()

    contacts: dict = get_contacts(sending_to)
    if contacts is not None:
        contacts[username] = "New chat"
        users[sending_to]['messages'][username] = list()

    write()

def delete_chat(username, delete_username):
    contacts: dict = get_contacts(username)
    messages: dict = users[username]['messages']
    contacts.pop(delete_username)
    messages.pop(delete_username)
    write()
    return get_contacts(username)

def notification(name):
    s = settings(name)
    if not s['notifications']:
        return
    sleep(1)
    notifications = users[name]["notifications"]
    if notifications != 0:
        email = users[name]['email']
        mail.send_notification(f'You have {notifications} new notifications\nhttps://educationgo.org/imessage', email, f'Unread messages for {name}')

def new_message(username, name, message):
    # Ensure the chat exists for both sender and recipient
    if name not in users[username]['messages']:
        users[username]['contacts'][name] = "New chat"
        users[username]['messages'][name] = []

    if username not in users[name]['messages']:
        users[name]['contacts'][username] = "New chat"
        users[name]['messages'][username] = []

    msgs = get_messages(username, name)

    # add new notification
    notifications = users[name]['notifications']
    users[name]['notifications'] += 1

    # Remove 'delivered' from last message if exists
    try:
        if msgs and (msgs[-1].get('delivered') or msgs[-1].get('delivered') == False):
            msgs[-1].pop('delivered')
    except Exception:
        pass

    # Append the new message to sender
    users[username]['messages'][name].append(dict(status='receiver', message=message, delivered=True))
    users[username]['contacts'][name] = message

    # Append the message to recipient
    users[name]['contacts'][username] = message
    users[name]['messages'][username].append(dict(status='sender', message=message))

    write()

    # notify recipient
    thread = Thread(target=notification, args=[name])
    thread.start()

def read_message(username, name):
    msgs = get_messages(username, name)
    try:
        msg = get_messages(username, name)[-1]
        # read the message
        msg['delivered'] = False

        users[name]['notifications'] = 0
        '''if msgs[-1] and msgs[-1].get('delivered'):
            msgs[-1].pop('delivered')'''
        write()

    except IndexError:
        return

def check_dlv(username, name) -> bool:
    try:
        msg = get_messages(username, name)[-1]
        return True if msg.get('delivered') else False
    except IndexError:
        return

def get_unread_count(username):
    """Get the total unread message count for a user"""
    return users[username].get('notifications', 0)

def settings(username) -> dict:
    return users[username]['settings']

def update_settings(username, s: dict):
    users[username]['settings'] = s
    write()

def change_uname(old_username, new_username):
    users[new_username] = users.pop(old_username)
    write()
