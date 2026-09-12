import json
import mail
from uuid import uuid4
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

def _unread_chats(username) -> dict:
    user = users[username]
    if 'unread_chats' not in user:
        user['unread_chats'] = {
            name: 1
            for name, messages in user.get('messages', {}).items()
            if any(message.get('status') == 'sender' and message.get('delivered') for message in messages)
        }
    unread = user['unread_chats']
    return unread

def get_unread_chats(username) -> set[str]:
    return {name for name, count in _unread_chats(username).items() if count > 0}

def get_group_members(group_id) -> list[str]:
    return [
        username for username, user in users.items()
        if group_id in user.get('messages', {})
    ]

def get_contact_labels(username) -> dict:
    return {
        name: get_group_name(name, username)
        for name in users[username].get('messages', {})
        if name.startswith('group_')
    }

def get_group_name(group_id, username=None) -> str:
    if username:
        label = users[username].get('group_names', {}).get(group_id)
        if isinstance(label, str):
            return label

    for user in users.values():
        label = user.get('group_names', {}).get(group_id)
        if isinstance(label, str):
            return label

    if username:
        contact = users[username].get('contacts', {}).get(group_id)
        if isinstance(contact, str):
            return contact
    return group_id

def create_group(username, group_name, members) -> str:
    group_id = f"group_{uuid4().hex}"
    group_members = list(dict.fromkeys([username, *members]))
    for member in group_members:
        if member not in users:
            raise ValueError(f"Unknown user: {member}")

    for member in group_members:
        users[member].setdefault('contacts', {})[group_id] = group_name
        users[member].setdefault('group_names', {})[group_id] = group_name
        users[member].setdefault('messages', {})[group_id] = []
        _unread_chats(member).pop(group_id, None)
    write()
    return group_id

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
    _unread_chats(username).pop(delete_username, None)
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
    if name.startswith('group_'):
        members = get_group_members(name)
        if username not in members:
            raise ValueError("User is not a member of this group")

        for member in members:
            messages = users[member]['messages'][name]
            status = 'receiver' if member == username else 'sender'
            messages.append(dict(status=status, message=message, sender=username))
            if member != username:
                _unread_chats(member)[name] = _unread_chats(member).get(name, 0) + 1
                users[member]['notifications'] += 1
        write()
        for member in members:
            if member != username:
                thread = Thread(target=notification, args=[member])
                thread.start()
        return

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
    _unread_chats(name)[username] = _unread_chats(name).get(username, 0) + 1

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

        if name.startswith('group_'):
            _unread_chats(username).pop(name, None)
        else:
            _unread_chats(username).pop(name, None)
        users[username]['notifications'] = sum(_unread_chats(username).values())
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
    unread = sum(_unread_chats(username).values())
    return unread if unread else users[username].get('notifications', 0)

def settings(username) -> dict:
    return users[username]['settings']

def update_settings(username, s: dict):
    users[username]['settings'] = s
    write()

def change_uname(old_username, new_username):
    users[new_username] = users.pop(old_username)
    write()
