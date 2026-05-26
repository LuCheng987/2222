'''
db
database file, containing all the logic to interface with the sql database
'''

from sqlite3 import IntegrityError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session,joinedload

from models import *
import bcrypt

from pathlib import Path

# creates the database directory
Path("database") \
    .mkdir(exist_ok=True)

# "database/main.db" specifies the database file
# change it if you wish
# turn echo = True to display the sql output
engine = create_engine("sqlite:///database/main.db", echo=False)

# initializes the database
Base.metadata.create_all(engine)


# def hash_password(password_String):
#     # turn plain text to bytes
#     password_bytes = password_String.encode('utf-8')
#     # generate salt
#     salt = bcrypt.gensalt()
#     # set hash
#     hashed_password = bcrypt.hashpw(password_bytes, salt)
#     # get hashed password and turn to String
#     return hashed_password.decode('utf-8')




# inserts a user to the database
def insert_user(username: str, password: str, role: str):
    # hashed_password = hash_password(password)
    hashed_password = password
    with Session(engine) as session:
        user = User(username=username, password=hashed_password, role=role)
        session.add(user)
        session.commit()




# gets a user from the database
def get_user(username: str):
    with Session(engine) as session:
        return session.get(User, username)
    
def online(username, status):
    with Session(engine) as session:
        user = session.query(User).filter_by(username=username).first()
        if user:
            user.online = status
            session.commit()
    

    
def get_role(username):
    with Session(engine) as session:
        user = session.query(User).filter_by(username=username).first()
        return user.role if user else 'User'
    
    
# check user
def validate_user_login(username, imput_password):
    with Session(engine) as session:
        user = session.query(User).filter_by(username=username).first()
        print(user, imput_password, user.password, user.username)
        if user and bcrypt.checkpw(imput_password.encode('utf-8'), user.password.encode('utf-8')):
            return True
        return False
    

def user_exists(user_id):
    with Session(engine) as session:
        user = session.query(User).filter_by(username=user_id).first()
        return user is not None
    
def create_room(room_id: int, owner: str):
    with Session(engine) as session:
        new_room = Room(room_id=room_id, owner=owner)
        session.add(new_room)
        session.commit()
    return True


# gets a user from the database
def if_room_exist(room_id: int):
    with Session(engine) as session:
        room= session.query(Room).filter_by(room_id = room_id).first()
    return room

def join_room(  room_id: int, sender: str) -> int:
        
    # with Session(engine) as session:
        
    #     room_membership = Room_Membership(room_id =room_id, user_id=sender)
    #     session.add(room_membership)
    #     session.commit()
    with Session(engine) as session:
        # 检查记录是否已存在
        existing_membership = session.query(Room_Membership).filter_by(room_id=room_id, user_id=sender).first()
        
        if existing_membership is None:
            # 记录不存在，插入新记录
            try:
                new_membership = Room_Membership(room_id=room_id, user_id=sender)
                session.add(new_membership)
                session.commit()
                print(f"User {sender} has joined room {room_id}")
            except IntegrityError as e:
                session.rollback()
                print(f"Failed to add user {sender} to room {room_id}: {e}")
        else:
            print(f"User {sender} is already a member of room {room_id}")

def leave_room(room_id: int, user_id: str):
    with Session(engine) as session:
        room_membership = session.query(Room_Membership).filter_by(room_id=room_id, user_id=user_id).first()
        
        if room_membership:
            session.delete(room_membership)
            session.commit()
            print(f"User {user_id} has been removed from room {room_id}")
        else:
            print(f"No membership found for user {user_id} in room {room_id}")



def save_message(content, sender_username, room_id):
     with Session(engine) as session:
        new_message = Message(content = content, sender_username = sender_username, room_id = room_id)
        session.add(new_message)
        session.commit()

def get_message(room_id: int):
    with Session(engine) as session:
        messages = session.query(Message).filter_by(room_id=room_id).order_by(Message.id).all()
        return messages
    

#article part    
def save_article(title,content,user,anonymous):
    with Session(engine) as session:
        article = Article(title = title, content = content, user= user,anonymous = anonymous )
        if user and user.mute:
             return {'success': False, 'message': 'you are muted and cannot post.'}
        session.add(article)
        session.commit()

def get_articles():
    with Session(engine) as session:
        articles = session.query(Article).options(joinedload(Article.user)).all()
        return articles
    
def get_article_page(ID):
    with Session(engine) as session:
        article = session.query(Article).filter_by(ID = ID).first()
        return article

def update_article(article):
    with Session(engine) as session:
        existing_article = session.query(Article).filter_by(ID = article.ID).first()
        if existing_article:
            existing_article.title = article.title
            existing_article.content = article.content
            existing_article.anonymous = article.anonymous  
            session.commit()

def delete_article(article):
    with Session(engine) as session:
        deleting_article = session.query(Article).filter_by(ID = article.ID).first()
        session.delete(deleting_article)
        session.commit()


def get_article_comments(article_id):
    with Session(engine) as session:
        return session.query(Comment).filter_by(article_id=article_id).options(joinedload(Comment.user)).all()


def save_comment(content, username, article_id, role):
    with Session(engine) as session:
        comment = Comment(content=content, user_id=username, article_id=article_id, role = role)
        session.add(comment)
        session.commit()

def delete_comment(comment_id):
    with Session(engine) as session:
        comment = session.query(Comment).filter_by(ID=comment_id).first()
        if comment:
            session.delete(comment)
            session.commit()
            return True
        return False
    


    
#friends part
def send_friend_request(user_id, friend_id):
    if not user_exists(friend_id):
        return {'success': False, 'message': 'User does not exist.'}

    with Session(engine) as session:
        existing_request = session.query(Friendship).filter_by(user_id=user_id, friend_id=friend_id).first()
        if existing_request:
            return {'success': False, 'message': 'Friend request already sent or already friends.'}

        friendship = Friendship(user_id=user_id, friend_id=friend_id)
        session.add(friendship)
        session.commit()
    return {'success': True, 'message': 'Friend request sent successfully.'}

def get_friend_status(user_id,friend_id, status):
    with Session(engine) as session:
        requests = session.query(Friendship).filter_by(user_id= user_id, friend_id=friend_id, status=status).all()
        
        return requests

def get_status(user_id, status):
    with Session(engine) as session:
        requests = session.query(Friendship).filter_by(friend_id=user_id, status=status).all()
        
        return requests
            
def accept_friend_request(user_id, friend_id):
    with Session(engine) as session:
        friendship = session.query(Friendship).filter_by(user_id=friend_id, friend_id=user_id, status='pending').first()
        if not friendship:
            return {'success': False, 'message': 'Friend request not found.'}

        friendship.status = 'accepted'
        relationship_2 = Friendship(user_id = user_id, friend_id = friend_id, status = 'accepted')
        session.add(relationship_2)
        session.commit()
    return {'success': True, 'message': 'Friend request accepted successfully.'}

def reject_friend_request(user_id, friend_id):
    with Session(engine) as session:
        friendship = session.query(Friendship).filter_by(user_id=friend_id, friend_id=user_id, status='pending').first()
        if not friendship:
            return {'success': False, 'message': 'Friend request not found.'}

        session.delete(friendship)
        session.commit()
    return {'success': True, 'message': 'Friend request rejected successfully.'}

def delete_friend(user_id, friend_id):
    with Session(engine) as session:
        friendship = session.query(Friendship).filter_by(user_id= friend_id, friend_id= user_id, status = "accepted").first()
        relationship_2 = session.query(Friendship).filter_by(user_id= user_id, friend_id= friend_id, status = "accepted").first()
        if friendship:
            session.delete(friendship)
            session.delete(relationship_2)
            session.commit()
            return {'success': True, 'message': 'Friend deleted successfully.'}
        else:
            return {'success': False, 'message': 'Friendship not found.'}


def get_friends(user_id,status):
    with Session(engine) as session:
        friendships = session.query(Friendship).filter_by(user_id = user_id, status = status).all()
        friends_list= []
        for friendship in friendships:
            friend_id = friendship.friend_id if friendship.user_id == user_id else friendship.user_id
            friend = session.query(User).filter_by(username=friend_id).first()
            if friend:
                friends_list.append(    {'username': friend.username, 'online': friend.online, 'role' : friend.role}   )

        return friends_list


def get_students():
    with Session(engine) as session:
        students = session.query(User).filter_by(role ='Student').all()
        student_list = [{'username': student.username} for student in students]
        return student_list 


def mute_student(username):
    with Session(engine) as session:
            student = session.query(User).filter_by(username=username).first()
            if student:
                student.mute = True
                session.commit()

def unmute_student(username):
    with Session(engine) as session:
            student = session.query(User).filter_by(username=username).first()
            if student:
                student.mute = False
                session.commit()
