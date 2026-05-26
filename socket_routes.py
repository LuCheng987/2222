'''
socket_routes
file containing all the routes related to socket.io
'''


from flask_socketio import join_room, emit, leave_room
from flask import request, session


#from models import Friendship, User
from app import socketio, db


#from models import Friendship, Message

try:
    from __main__ import socketio
except ImportError:
    from app import socketio

from models import Room

import db

room = Room()

# when the client connects to a socket
# this event is emitted when the io() function is called in JS
@socketio.on('connect')
def connect():
    username = request.cookies.get("username")
    room_id = request.cookies.get("room_id")
    if room_id is None or username is None:
        return
    # socket automatically leaves a room on client disconnect
    # so on client connect, the room needs to be rejoined
    db.online(username, True)
    role = db.get_role(username)
    emit("incoming", (f"{username} has connected", "green"))
    emit("user_status", {"username": username, "online": True, "role": role}, broadcast=True)


# event when client disconnects
# quite unreliable use sparingly
@socketio.on('disconnect')
def disconnect():
    username = request.cookies.get("username")
    room_id = request.cookies.get("room_id")
    if room_id is None or username is None:
        return
    db.online(username, False)
    emit("incoming", (f"{username} has disconnected, ,is_online: {False}", "red"))
    emit("user_status", {"username": username, "online": False}, broadcast=True)

# send message event handler
@socketio.on("send")
def send(sender_username, message, room_id):
   
    db.save_message(content=message, sender_username= sender_username, room_id= room_id)
    emit("incoming", (f"{sender_username}: {message}"), to=room_id)


#@socketio.on("encode")
def send_encryption(encryption, room_id):
    emit("encrypt_key", encryption, to=room_id)
    

           

@socketio.on("join")
def join(receiver_name):
    try:
        receiver_name = int(receiver_name)
    except ValueError:
        return "Invalid room number"
    
    if receiver_name <= 0:
        return "Invalid room number"
    
    room_exist = db.if_room_exist(receiver_name)
    if not room_exist:
        db.create_room(receiver_name, session["username"])
    
    user = db.get_user(session["username"])
    if user and user.mute:
        return 'You are muted and cannot join the room'
    
    db.join_room(receiver_name, session["username"])
    
    print("receiver name: " + str(receiver_name))
    join_room(receiver_name)
    emit("incoming", (f'{session["username"]} has joined the room. Room ID is {receiver_name}.', "green"), to=receiver_name)
    
    # 获取该房间的所有消息
    messages = db.get_message(receiver_name)
    # 逐条发送消息
    for message in messages:
        emit("incoming", (f"{message.sender_username}: {message.content}"), to=receiver_name)

    return receiver_name





# leave room event handler
@socketio.on("leave")
def leave(username, receiver_name):
    emit("incoming", (f"{username} has left the room.", "red"), to=receiver_name)
    leave_room(receiver_name)
    db.leave_room(receiver_name, username)
    
   
    


@socketio.on("logout")
def logout():
    return "index.jinja"


@socketio.on("send_friend_request")
def send_friend_request(sender_username, receiver_username):
    sender = User.query.filter_by(username=sender_username).first()
    receiver = User.query.filter_by(username=receiver_username).first()

    if not receiver:
        emit("incoming", ("Unknown receiver!", "red"))
        return

    if not sender:
        emit("incoming", ("Unknown sender!", "red"))
        return

    existing_request = Friendship.query.filter(
        (Friendship.user_id == sender.id) & (Friendship.friend_id == receiver.id)
    ).first()

    if existing_request:
        emit("incoming", ("Friend request already sent or already friends", "red"))
        return

    new_friend_request = Friendship(user_id=sender.id, friend_id=receiver.id, status='pending')
    db.session.add(new_friend_request)

    try:
        db.session.commit()
        emit("incoming", ("Friend request sent successfully", "green"))
    except Exception as e:
        db.session.rollback()
        emit("incoming", ("Failed to send friend request due to an error", "red"))
        print(str(e))





    


