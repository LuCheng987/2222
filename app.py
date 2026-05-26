'''
app.py contains all of the server application
this is where you'll find all of the get/post request handlers
the socket event handlers are inside of socket_routes.py
'''

from flask import Flask, render_template, request, abort, url_for, session, jsonify
from flask_socketio import SocketIO
from models import Article, User
from sqlalchemy.exc import SQLAlchemyError
import db
import secrets
import bcrypt


# import logging

# this turns off Flask Logging, uncomment this to turn off Logging
# log = logging.getLogger('werkzeug')
# log.setLevel(logging.ERROR)

app = Flask(__name__)

# secret key used to sign the session cookie
app.config['SECRET_KEY'] = secrets.token_hex()
socketio = SocketIO(app)

# don't remove this!!
import socket_routes

# index page
@app.route("/")
def index():
    return render_template("index.jinja")

# login page
@app.route("/login")
def login():    
    return render_template("login.jinja")

online_users = {}

# handles a post request when the user clicks the log in button
@app.route("/login/user", methods=["POST"])
def login_user():
    if not request.is_json:
        abort(404)

    username = request.json.get("username")
    online_users[username] = True
    input_password = request.json.get("password")
    if (not username or " " in username) or (not input_password or " " in input_password):
        return 'Invalid username or password'
    
    user =  db.get_user(username)
    if user is None:
        return "Error: User does not exist!"
    #check user validate with hashed-utf password and input passord
    if db.validate_user_login(username, input_password) == False:
        
        return f"Error: Password does not match!"
    
  
    session["username"] = username
   
    return url_for('home', username=request.json.get("username"))

# logout and delet user from current session 
@app.route('/logout/user', methods=["GET"])
def logout_user():
    username = session.get("username")
    # if username in online_users:
    #     online_users[username] = False
    session.pop("username")
    
    #then direct to the index page
    return render_template("index.jinja") 



# handles a get request to the signup page
@app.route("/signup")
def signup():
    return render_template("signup.jinja")

# handles a post request when the user clicks the signup button
@app.route("/signup/user", methods=["POST"])
def signup_user():
    if not request.is_json:
        abort(404)
    username = request.json.get("username")
    password = request.json.get("password")
    role = request.json.get("role")
    if (not username or " " in username) or (not password or " " in password):
        return 'Invalid username or password'
                    
    if db.get_user(username) is None:

        password_bytes = password.encode('utf-8')
        #generate salt
        salt = bcrypt.gensalt()
        #set hash
        hashed_password = bcrypt.hashpw(password_bytes, salt)
        #get hashed password and turn to String
        password = hashed_password.decode('utf-8')
       
        db.insert_user(username, password, role)
        session["username"] = username
        return url_for('home', username=username)
    return "Error: User already exists!"

# handler when a "404" error happens
@app.errorhandler(404)
def page_not_found(_):
    return render_template('404.jinja'), 404

# home page, where the messaging app is
@app.route("/home")
def home():
    if request.args.get("username") is None:
        abort(404)
    username = request.args.get("username")
    role = db.get_role(username = username)  # 从 session 获取 role，默认值为 'User'
    return render_template("home.jinja", username= username ,role = role) 




# @app.route('/get_online_friends', methods=['GET'])
# def get_online_friends():
#     user_id = request.args.get('user_id')
#     # 获取用户的好友列表
#     online_friends = []
#     for friend_id in Friendship[user_id]:
#         if friend_id in online_users:
#             online_friends.append(friend_id)
#     return jsonify({'online_friends': online_friends})




#send the friendship request
@app.route('/add_friend', methods=['POST'])
def add_friend():
    data = request.get_json()
    user_id = data.get('user_id')
    friend_id = data.get('friend_id')

    if not db.add(user_id, friend_id):
        return jsonify({'message': 'Friend added successfully.'})
    else:
        return jsonify({'message': 'Invalid user'})
    



@app.route('/article_forum')
def article_forum():
    articles = db.get_articles()
    username = session['username']
    role = db.get_role(username)
    return render_template('forum.jinja', articles=articles,username = username,role = role)

@app.route('/article/<int:article_id>')
def view_article(article_id):
    article = db.get_article_page(article_id)
    author = article.username
    comments = db.get_article_comments(article_id)
    author_role = db.get_role(author)
    user = db.get_user(session["username"])
    if article is None:
        return "Article not found", 404
    print(article)
    return render_template('article_detail.jinja', article=article,comments = comments, role = author_role , user = user)



@app.route('/create_article', methods=['GET', 'POST'])
def create_article():
    if 'username' not in session:
        abort(404)
    
    message = None
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        username = session['username']
       
        anonymous = 'anonymous' in request.form  # 检查是否勾选匿名
        # 从数据库中获取 User 对象
        user = db.get_user(username)
        role = db.get_role(username)
        if user is None:
            return 'did not found user'
        else:
            db.save_article(title=title, content=content, user=user, anonymous = anonymous)

            return render_template("home.jinja", username=username, role= role)

    
    return render_template("article.jinja", username=session['username'])


@app.route('/edit_article/<int:article_id>', methods=['POST'])
def edit_article(article_id):
    print("editing")
    article_id = db.get_article_page(article_id)
    # role = db.get_role(session['username'])
    # if role == 'Student':
    #     return jsonify({'success': False, 'message': 'You do not have permission to edit this article.'})

    data = request.get_json()
    new_content = data.get('content')
    return new_content,article_id



@app.route('/save_article/<int:article_id>', methods=['POST'])
def save_new_content(article_id):
    article = db.get_article_page(article_id)  # 这里应返回的是 Article 实例
    if not article:
        return jsonify({'success': False, 'message': 'Article not found.'})
    
    data = request.get_json()
    new_content = data.get('content')
    role = db.get_role(session['username'])
    if role == 'Student':
        return jsonify({'success': False, 'message': 'You do not have permission to edit this article.'})
    if new_content:
        article.content = new_content
        db.update_article(article)
        print("saved")
        return jsonify({'success': True, 'message': 'Article updated successfully.'})
    return jsonify({'success': False, 'message': 'Invalid content.'})


@app.route('/delete_article/<int:article_id>', methods=['POST'])
def delete_article(article_id):
    article = db.get_article_page(article_id)
    print(article.username)
    role = db.get_role(session['username'])
    if role == 'Student':
        return jsonify({'success': False, 'message': 'You do not have permission to delete this article.'})

    db.delete_article(article)
    print("deleted")
    return jsonify({'success': True, 'message': 'Article deleted successfully.'})



@app.route('/submit_comment/<int:article_id>', methods=['POST'])
def submit_comment(article_id):
    data = request.get_json()
    content = data.get('content')
    username = session['username']
    role = db.get_role(username)
    print(role)
    # if db_operations.user_muted(username):
    #     return jsonify({'success': False, 'message': 'You are muted and cannot submit comments.'})
    
    db.save_comment(content, username, article_id, role)
    return jsonify({'success': True, 'message': 'Comment added successfully.'})


@app.route('/delete_comment/<int:comment_id>', methods=['DELETE'])
def delete_comment(comment_id):
    try:
        db.delete_comment(comment_id)
        return jsonify({'success': True, 'message': 'Comment deleted successfully.'})
    except SQLAlchemyError as e:
        return jsonify({'success': False, 'message': 'Failed to delete comment.'}), 500



@app.route('/send_friend_request', methods=['POST'])
def send_friend_request():
    data = request.get_json()
    user_id = data.get('user_id')
    friend_id = data.get('friend_id')

    if friend_id == user_id:
        return jsonify({'message': 'You cannot add yourself'}), 400
    # 检查用户是否存在
    friend_exists = db.get_user(friend_id)
    if  not friend_exists:
        return jsonify({'message': 'User not found'}), 404
    
    existing_friend = db.get_friend_status(user_id,friend_id, "accepted")
    if existing_friend:
        return jsonify({'message': 'Already friends'}), 400
    if db.get_friend_status(user_id,friend_id, "pending"):
        return jsonify({'message': 'Friend request already sent'}), 400
    
    new_request = db.send_friend_request(user_id, friend_id)
    print(new_request)
    socketio.emit('new_friend_request', {'user_id': user_id, 'friend_id': friend_id}, room=friend_id)
    return jsonify({'message': 'Friend request sent successfully'}), 200

 

@app.route('/get_friend_requests', methods=['GET'])
def get_friend_requests():
    username = request.args.get('username')
    pending_requests = db.get_status(username, "pending")
    return jsonify({'friend_requests': [{'user_id': req.user_id} for req in pending_requests]})



@app.route('/accept_friend_request', methods=['POST'])
def accept_friend_request():
    data = request.get_json()
    user_id = data.get('user_id')
    friend_id = data.get('friend_id')

    # 假设您有一个FriendRequest模型和一个Friend模型
    friend_request = db.get_status(user_id,"pending")
    if friend_request:
        db.accept_friend_request(user_id,friend_id)
        return jsonify({'success': True, 'message': 'Friend request accepted'})
    else:
        return jsonify({'success': False, 'message': 'Friend request not found'})
    


@app.route('/reject_friend_request', methods=['POST'])
def reject_friend_request():
    data = request.get_json()
    user_id = data.get('user_id')
    friend_id = data.get('friend_id')

    friend_request = db.get_status(user_id,"pending")
    if friend_request:
        db.reject_friend_request(user_id, friend_id)
        return jsonify({'success': True, 'message': 'Friend request rejected'})
    else:
        return jsonify({'success': False, 'message': 'Friend reject not found'})
    


@app.route('/get_friends', methods=['GET'])
def get_friends():
    
    username = request.args.get('username')
    friends = db.get_status(username, "accepted") and db.get_status(username, "accepted")

    friends_list = [{'name': friend.user_id, 'role': db.get_role(friend.user_id)} for friend in friends]

    return jsonify({'success': True, 'friends': friends_list})

@app.route('/delete_friend', methods=['POST'])
def delete_friend():
    data = request.get_json()
    user_id = data.get('user_id')
    friend_id = data.get('friend_id')
    print(user_id, friend_id)

    if db.delete_friend(user_id, friend_id):
        print("YYYYYes")

    return jsonify({'success': True, 'message': 'Friend deleted'})
   

@app.route('/get_online', methods=['GET'])
def get_online():
    username = request.args.get('username')
    user = db.get_user(username)
    if not user:
            return jsonify({'success': False, 'message': 'User not found'})
        
    friends = db.get_friends(user.username, 'accepted')
    return jsonify({'success': True, 'friends': friends})



@app.route('/get_students', methods=['GET'])
def get_students():
    students = db.get_students()

    return jsonify(success=True, students=students)

@app.route('/mute_student', methods=['POST'])
def mute_student():
    data = request.get_json()
    username = data.get('username')
    if username:
        db.mute_student(username)
        return jsonify(success=True, message='Student muted')
    else:
        return jsonify(success=False, message='Invalid username'), 400
    

@app.route('/unmute_student', methods=['POST'])
def unmute_student():
    data = request.get_json()
    username = data.get('username')
    if db.get_user(username).mute == True:
        db.unmute_student(username)
        return jsonify(success=True, message='Student unmuted')
    else:
        return jsonify(success=False, message='Invalid username'), 400
    





if __name__ == '__main__':
    socketio.run(app, ssl_context=('localhost.crt','localhost.key'))
