'''
models
defines sql alchemy data models
also contains the definition for the room class used to keep track of socket.io rooms

Just a sidenote, using SQLAlchemy is a pain. If you want to go above and beyond, 
do this whole project in Node.js + Express and use Prisma instead, 
Prisma docs also looks so much better in comparison

or use SQLite, if you're not into fancy ORMs (but be mindful of Injection attacks :) )
'''

from sqlalchemy import PrimaryKeyConstraint, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from typing import Dict
from sqlalchemy import Column, ForeignKey, String, UniqueConstraint, Enum, Integer,Boolean, Text,  Sequence
from sqlalchemy.orm import declarative_base, relationship

# data models
class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'User'
    username = Column(String(255), primary_key=True)
    password = Column(String(255))
    role = Column(String(255))
    online = Column(Boolean, default=False)
    mute = Column(Boolean, default=False)
    articles = relationship("Article", back_populates="user")
    comments = relationship("Comment", back_populates="user")
    sent_requests = relationship("Friendship", foreign_keys="[Friendship.user_id]", back_populates="user", cascade="all, delete-orphan")
    received_requests = relationship("Friendship", foreign_keys="[Friendship.friend_id]", back_populates="friend", cascade="all, delete-orphan")

# 定义 Article 类
class Article(Base):
    __tablename__ = 'Article'
    ID = Column(Integer, Sequence('article_id_seq'), primary_key=True, autoincrement=True)
    content = Column(String)
    title = Column(String)
    anonymous = Column(Boolean, default=False)
    username = Column(String(255), ForeignKey('User.username'))
    user = relationship("User", back_populates="articles")
    comments = relationship("Comment", back_populates="article")

    def __repr__(self):
        return f'<Article {self.title}>'

# 定义 Comment 类
class Comment(Base):
    __tablename__ = 'Comment'
    ID = Column(Integer, Sequence('comment_id_seq'), primary_key=True)
    content = Column(String)
    user_id = Column(String(255), ForeignKey('User.username'))
    article_id = Column(Integer, ForeignKey('Article.ID'))
    role = Column(String(255))
    user = relationship("User", back_populates="comments")
    article = relationship("Article", back_populates="comments")


# stateful counter used to generate the room id
class Counter():
    def __init__(self):
        self.counter = 0
    
    def get(self):
        self.counter += 1
        return self.counter
    
# Room class, used to keep track of which username is in which room

class Room(Base):
    __tablename__ = 'Room'
    room_id = Column(Integer,primary_key=True)
    owner = Column(String(255), ForeignKey('User.username'))
    messages = relationship("Message", back_populates="room")
    # gets the room id from a user

class Room_Membership(Base):
    __tablename__ = 'room_membership'
    room_id =  Column(Integer, ForeignKey('Room.room_id'),primary_key=True)
    user_id = Column(String(255), ForeignKey('User.username'),primary_key=True)
    
    __table_args__ = tuple(
        PrimaryKeyConstraint('room_id', 'user_id')
    )
    

    
class Message(Base):
    __tablename__ = 'Message'
    id = Column(Integer, primary_key=True, autoincrement=True)
    content = Column(String, nullable=False)
    sender_username = Column(String(255), ForeignKey('User.username'))
    room_id = Column(Integer, ForeignKey('Room.room_id'))

    room = relationship("Room", back_populates="messages")
    sender = relationship("User")
    

class Friendship(Base):
    __tablename__ = 'Friendship'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(255), ForeignKey('User.username'))
    friend_id = Column(String(255), ForeignKey('User.username'))
    status = Column(String(50), default="pending")  # 'pending', 'accepted', 'rejected'
    user = relationship("User", foreign_keys=[user_id], back_populates="sent_requests")
    friend = relationship("User", foreign_keys=[friend_id], back_populates="received_requests")
    
    __table_args__ = (UniqueConstraint('user_id', 'friend_id', name='_user_friend_uc'),)



    

    
