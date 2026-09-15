import json
import mail
import os
import random
import re
from uuid import uuid4
from datetime import datetime, timezone
from threading import Thread
from time import sleep

with open('users.json', 'r', encoding='utf-8',) as f:
    users: dict = json.load(f)

def write():
    with open('users.json', 'w', encoding='utf-8') as f:
        json.dump(users, f, indent=4, ensure_ascii=False)

FLUTTER_POSTS_FILE = os.path.join(os.path.dirname(__file__), 'flutter_posts.json')

def _flutter_store() -> dict:
    try:
        with open(FLUTTER_POSTS_FILE, 'r', encoding='utf-8') as f:
            store = json.load(f)
    except FileNotFoundError:
        store = {'posts': []}
    store.setdefault('posts', [])
    store.setdefault('profile_pictures', {})
    store.setdefault('verified_users', [])
    if 'admin' not in store['verified_users']:
        store['verified_users'].append('admin')
        _write_flutter_store(store)
    return store

def _write_flutter_store(store):
    with open(FLUTTER_POSTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(store, f, indent=4, ensure_ascii=False)

def get_flutter_posts() -> list[dict]:
    return list(reversed(_flutter_store()['posts']))

def get_flutter_profile_picture(username) -> str | None:
    return _flutter_store().setdefault('profile_pictures', {}).get(username)

def get_flutter_profile_pictures() -> dict:
    return dict(_flutter_store().setdefault('profile_pictures', {}))

def get_flutter_aura(username) -> int:
    store = _flutter_store()
    posts = store['posts']
    authored = [post for post in posts if post.get('username') == username]
    likes_received = sum(len(post.get('likes', [])) for post in authored)
    replies_received = sum(
        1 for post in posts
        if post.get('parent_id') and any(
            parent.get('id') == post.get('parent_id') and parent.get('username') == username
            for parent in posts
        )
    )
    followers = sum(
        username in names
        for names in store.setdefault('following', {}).values()
        if isinstance(names, list)
    )
    likes_given = sum(username in post.get('likes', []) for post in posts)
    return (
        len(authored) * 10
        + likes_received * 2
        + replies_received * 3
        + followers * 5
        + likes_given
    )

def flutter_account_exists(username) -> bool:
    store = _flutter_store()
    if username in users or username in store.get('profile_pictures', {}) or username in store.get('verified_users', []):
        return True
    if username in store.get('following', {}):
        return True
    return any(post.get('username') == username for post in store['posts'])

def is_flutter_verified(username) -> bool:
    return username in _flutter_store().setdefault('verified_users', [])

def get_flutter_verified_users() -> list[str]:
    return list(_flutter_store().setdefault('verified_users', []))

def set_flutter_verified(username, verified=True):
    store = _flutter_store()
    verified_users = store.setdefault('verified_users', [])
    if verified and username not in verified_users:
        verified_users.append(username)
    elif not verified and username in verified_users:
        verified_users.remove(username)
    _write_flutter_store(store)

def _normalize_flutter_tags(tags) -> list[str]:
    if isinstance(tags, str):
        tags = tags.split(',') if ',' in tags else tags.split()
    if not isinstance(tags, (list, tuple)):
        return []
    normalized = []
    for tag in tags:
        value = re.sub(r'[^A-Za-z0-9_]', '', str(tag).lstrip('#')).lower()
        if value and value not in normalized:
            normalized.append(value)
    return normalized[:5]

def resolve_flutter_username(handle: str) -> str | None:
    """Return the stored account name for a case-insensitive mention handle."""
    candidates = set(users)
    store = _flutter_store()
    candidates.update(store.get('profile_pictures', {}))
    candidates.update(store.get('verified_users', []))
    candidates.update(post.get('username') for post in store['posts'])
    return next(
        (candidate for candidate in candidates if candidate and candidate.casefold() == handle.casefold()),
        None
    )

def get_flutter_mentions(message: str) -> list[str]:
    handles = re.findall(r'(?<![\w@])@([A-Za-z0-9_]+)', message or '')
    mentions = []
    for handle in handles:
        username = resolve_flutter_username(handle)
        if username and username not in mentions:
            mentions.append(username)
    return mentions

def get_flutter_trending_tags(limit=3) -> list[dict]:
    counts = {}
    for post in _flutter_store()['posts']:
        for tag in post.get('tags', []):
            counts[tag] = counts.get(tag, 0) + 1
    ranked = [
        {'tag': tag, 'count': count}
        for tag, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]
    return ranked[:limit]

def get_flutter_tag_posts(tag) -> list[dict]:
    normalized = _normalize_flutter_tags(tag)
    if not normalized:
        return []
    selected_tag = normalized[0]
    store = _flutter_store()
    roots = [
        post for post in reversed(store['posts'])
        if post.get('parent_id') is None and selected_tag in post.get('tags', [])
    ]
    root_ids = {post['id'] for post in roots}
    replies = [
        post for post in reversed(store['posts'])
        if post.get('parent_id') in root_ids
    ]
    return roots + replies

def get_flutter_top_accounts(username, limit=3) -> list[dict]:
    following = _flutter_store().setdefault('following', {})
    candidates = set(users)
    for names in following.values():
        if isinstance(names, list):
            candidates.update(names)
    follower_counts = {}
    for account in candidates:
        if account == username:
            continue
        count = sum(
            account in names for names in following.values()
            if isinstance(names, list)
        )
        if count:
            follower_counts[account] = count
    return [
        {
            'username': account,
            'followers': count,
            'picture': get_flutter_profile_picture(account),
            'is_following': account in following.get(username, [])
        }
        for account, count in sorted(
            follower_counts.items(),
            key=lambda item: (-item[1], item[0].casefold())
        )[:limit]
    ]

def get_flutter_search(query, limit=50) -> tuple[list[dict], list[str]]:
    term = query.strip().casefold()
    if not term:
        return [], []
    store = _flutter_store()
    users_found = sorted(
        {
            post['username'] for post in store['posts']
            if term in post['username'].casefold()
        } | {
            account for account in users
            if term in account.casefold()
        },
        key=str.casefold
    )[:limit]
    matching_roots = [
        post for post in reversed(store['posts'])
        if post.get('parent_id') is None and (
            term in post.get('message', '').casefold()
            or term in post.get('username', '').casefold()
            or any(term in tag.casefold() for tag in post.get('tags', []))
        )
    ]
    root_ids = {post['id'] for post in matching_roots}
    replies = [
        post for post in reversed(store['posts'])
        if post.get('parent_id') in root_ids
    ]
    return matching_roots + replies, users_found

def get_flutter_explore(username) -> tuple[list[dict], list[str]]:
    store = _flutter_store()
    posts = store['posts']
    following = store.setdefault('following', {}).get(username, [])
    followed_posts = {}
    for post in posts:
        if post['username'] in following and post.get('parent_id') is None:
            followed_posts[post['username']] = post
    selected_users = random.sample(list(followed_posts), min(3, len(followed_posts)))
    featured = [followed_posts[user] for user in selected_users]
    featured_ids = {post['id'] for post in featured}
    general = [
        post for post in reversed(posts)
        if post.get('parent_id') is None and post['id'] not in featured_ids
    ]
    ordered_roots = featured + general
    root_ids = {post['id'] for post in ordered_roots}
    replies = [post for post in reversed(posts) if post.get('parent_id') in root_ids]
    return ordered_roots + replies, [post['id'] for post in featured]

def get_flutter_notifications(username) -> list[dict]:
    return list(reversed([
        notification for notification in _flutter_store().setdefault('notifications', [])
        if notification['recipient'] == username
    ]))

def _add_flutter_notification(recipient, actor, kind, post_id=None):
    if recipient == actor:
        return
    store = _flutter_store()
    store.setdefault('notifications', []).append({
        'id': uuid4().hex,
        'recipient': recipient,
        'actor': actor,
        'kind': kind,
        'post_id': post_id,
        'created_at': datetime.now(timezone.utc).isoformat()
    })
    _write_flutter_store(store)

def get_flutter_profile(username) -> dict:
    store = _flutter_store()
    posts = [post for post in store['posts'] if post['username'] == username]
    following = store.setdefault('following', {})
    followers = [user for user, names in following.items() if username in names]
    return {
        'username': username,
        'posts': posts,
        'total_likes': sum(len(post['likes']) for post in posts),
        'followers': followers,
        'following': following.get(username, []),
        'is_verified': username in store.setdefault('verified_users', [])
    }

def toggle_flutter_follow(follower, followed) -> bool:
    if follower == followed:
        raise ValueError('You cannot follow yourself.')
    store = _flutter_store()
    following = store.setdefault('following', {})
    names = following.setdefault(follower, [])
    if followed in names:
        names.remove(followed)
        is_following = False
    else:
        names.append(followed)
        is_following = True
    _write_flutter_store(store)
    if is_following:
        _add_flutter_notification(followed, follower, 'follow')
    return is_following

def _find_flutter_post(post_id):
    return next((post for post in _flutter_store()['posts'] if post['id'] == post_id), None)

def create_flutter_post(username, message, parent_id=None, image=None, tags=None, poll_options=None) -> dict:
    message = message.strip()
    if (not message and not image) or len(message) > 280:
        raise ValueError('Posts and replies must be between 1 and 280 characters.')
    if parent_id and not _find_flutter_post(parent_id):
        raise ValueError('The post you are replying to no longer exists.')
    if isinstance(poll_options, str):
        poll_options = poll_options.splitlines()
    normalized_poll = []
    if poll_options:
        for option in poll_options:
            option = str(option).strip()
            if option and option not in normalized_poll:
                normalized_poll.append(option)
        if len(normalized_poll) < 2 or len(normalized_poll) > 4 or any(len(option) > 80 for option in normalized_poll):
            raise ValueError('Polls must have 2 to 4 choices of 80 characters or fewer.')
        if parent_id:
            raise ValueError('Replies cannot contain polls.')

    post = {
        'id': uuid4().hex,
        'username': username,
        'message': message,
        'created_at': datetime.now(timezone.utc).isoformat(),
        'parent_id': parent_id,
        'image': image,
        'tags': _normalize_flutter_tags(tags),
        'poll': {
            'options': normalized_poll,
            'votes': {}
        } if normalized_poll else None,
        'likes': [],
        'dislikes': []
    }
    store = _flutter_store()
    store['posts'].append(post)
    _write_flutter_store(store)
    for mentioned_username in get_flutter_mentions(message):
        _add_flutter_notification(mentioned_username, username, 'mention', post['id'])
    if parent_id:
        parent = _find_flutter_post(parent_id)
        if parent:
            _add_flutter_notification(parent['username'], username, 'reply', parent_id)
    return post

def delete_flutter_post(username, post_id):
    store = _flutter_store()
    post = next((item for item in store['posts'] if item['id'] == post_id), None)
    if not post:
        raise ValueError('Post not found.')
    if post['username'] != username:
        raise ValueError('You can only delete your own posts.')
    deleted_ids = {post_id}
    if post.get('parent_id') is None:
        deleted_ids.update(
            item['id'] for item in store['posts']
            if item.get('parent_id') == post_id
        )
    store['posts'] = [item for item in store['posts'] if item['id'] not in deleted_ids]
    _write_flutter_store(store)

def react_to_flutter_post(username, post_id, reaction):
    store = _flutter_store()
    post = next((item for item in store['posts'] if item['id'] == post_id), None)
    if not post or reaction not in ('like', 'dislike'):
        raise ValueError('Invalid post reaction.')

    selected = post['likes'] if reaction == 'like' else post['dislikes']
    other = post['dislikes'] if reaction == 'like' else post['likes']
    if username in selected:
        selected.remove(username)
    else:
        if username in other:
            other.remove(username)
        selected.append(username)
    _write_flutter_store(store)
    if username != post['username']:
        _add_flutter_notification(post['username'], username, reaction, post_id)
    return post

def vote_flutter_poll(username, post_id, option_index) -> dict:
    store = _flutter_store()
    post = next((item for item in store['posts'] if item['id'] == post_id), None)
    if not post or not post.get('poll'):
        raise ValueError('Poll not found.')
    try:
        option_index = int(option_index)
    except (TypeError, ValueError):
        raise ValueError('Invalid poll choice.')
    poll = post['poll']
    if option_index < 0 or option_index >= len(poll['options']):
        raise ValueError('Invalid poll choice.')
    poll.setdefault('votes', {})[username] = option_index
    _write_flutter_store(store)
    return post

def get_contacts(username):
    return users.get(username, {}).get('contacts', {})

def ensure_messaging_user(username):
    if username in users:
        user = users[username]
        user.setdefault('contacts', {})
        user.setdefault('messages', {})
        user.setdefault('notifications', 0)
        user.setdefault('settings', {'theme': 'light', 'notifications': True})
        user.setdefault('unread_chats', {})
        return
    users[username] = {
        'contacts': {},
        'messages': {},
        'notifications': 0,
        'settings': {'theme': 'light', 'notifications': True},
        'unread_chats': {},
    }
    write()

def get_messages(username, name) -> list[dict]:
    return users.get(username, {}).get('messages', {}).get(name, [])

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
    if username not in users:
        return set()
    return {name for name, count in _unread_chats(username).items() if count > 0}

def get_group_members(group_id) -> list[str]:
    return [
        username for username, user in users.items()
        if group_id in user.get('messages', {})
    ]

def get_contact_labels(username) -> dict:
    if username not in users:
        return {}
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
    ensure_messaging_user(username)
    ensure_messaging_user(sending_to)
    contacts: dict = get_contacts(username)
    contacts[sending_to] = "New chat"
    users[username]['messages'][sending_to] = list()

    contacts: dict = get_contacts(sending_to)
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
    ensure_messaging_user(username)
    if not name.startswith('group_'):
        ensure_messaging_user(name)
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
