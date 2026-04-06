from flask import Flask, render_template, request, redirect, url_for
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SECRET_KEY'] = 'OA123456'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 上传配置
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# 确保上传目录存在
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
db = SQLAlchemy(app)

# 数据库模型
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Location(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    order_id = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    image = db.Column(db.String(200))
    tags = db.Column(db.String(200))
    location = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    quantity = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# 创建数据库
with app.app_context():
    db.create_all()

@app.route('/')
@app.route('/login')
def login():
    return render_template('login.html')

@app.route('/index')
def index():
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # 从数据库获取统计数据
    total_items = Item.query.count()
    total_locations = len(set(item.location for item in Item.query.all()))
    total_quantity = sum(item.quantity for item in Item.query.all())
    recent_items = Item.query.order_by(Item.created_at.desc()).limit(5).all()
    
    return render_template('index.html', 
                         title='Home', 
                         message='Welcome to Flask!', 
                         current_time=current_time,
                         total_items=total_items,
                         total_locations=total_locations,
                         total_quantity=total_quantity,
                         recent_items=recent_items)

@app.route('/items', methods=['GET', 'POST'])
def items():
    if request.method == 'POST':
        name = request.form['name']
        tags = ' '.join(request.form['tags'].split())
        location = request.form['location']
        description = request.form['description']
        quantity = int(request.form['quantity'])
        
        # 检查物品名称是否已存在
        existing_item = Item.query.filter_by(name=name).first()
        if existing_item:
            locations = Location.query.order_by(Location.order_id, Location.id).all()
            return render_template('items.html', error='物品名称已存在，请使用其他名称', locations=locations)
        
        # 处理文件上传
        image_path = ''
        if 'image' in request.files:
            file = request.files['image']
            if file.filename != '':
                filename = secure_filename(file.filename)
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                image_path = f'/static/uploads/{filename}'
        
        new_item = Item(
            name=name, 
            image=image_path, 
            tags=tags, 
            location=location, 
            description=description, 
            quantity=quantity
        )
        db.session.add(new_item)
        db.session.commit()
        
        locations = Location.query.order_by(Location.order_id, Location.id).all()
        return render_template('items.html', success='物品添加成功', locations=locations)
    
    # 获取所有位置
    locations = Location.query.order_by(Location.order_id, Location.id).all()
    return render_template('items.html', locations=locations)

@app.route('/items/list')
def items_list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    items_paginated = Item.query.paginate(page=page, per_page=per_page, error_out=False)
    return render_template('items_list.html', items=items_paginated.items, pagination=items_paginated)

@app.route('/items/edit/<int:id>', methods=['GET', 'POST'])
def edit_item(id):
    item = Item.query.get_or_404(id)
    if request.method == 'POST':
        name = request.form['name']
        
        # 检查物品名称是否已存在（排除当前物品）
        existing_item = Item.query.filter_by(name=name).filter(Item.id != id).first()
        if existing_item:
            locations = Location.query.order_by(Location.order_id, Location.id).all()
            return render_template('items_edit.html', item=item, error='物品名称已存在，请使用其他名称', locations=locations)
        
        item.name = name
        item.tags = ' '.join(request.form['tags'].split())
        item.location = request.form['location']
        item.description = request.form['description']
        item.quantity = int(request.form['quantity'])
        
        # 处理文件上传
        if 'image' in request.files:
            file = request.files['image']
            if file.filename != '':
                filename = secure_filename(file.filename)
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                item.image = f'/static/uploads/{filename}'
        
        db.session.commit()
        return redirect(url_for('items_list'))
    # 获取所有位置
    locations = Location.query.order_by(Location.order_id, Location.id).all()
    return render_template('items_edit.html', item=item, locations=locations)

@app.route('/items/delete/<int:id>')
def delete_item(id):
    item = Item.query.get_or_404(id)
    db.session.delete(item)
    db.session.commit()
    return redirect(url_for('items_list'))

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if request.method == 'POST':
        location_name = request.form['location_name']
        
        # 检查位置名称是否已存在
        existing_location = Location.query.filter_by(name=location_name).first()
        if existing_location:
            locations = Location.query.order_by(Location.order_id, Location.id).all()
            return render_template('settings.html', error='位置名称已存在，请使用其他名称', locations=locations)
        
        new_location = Location(name=location_name)
        db.session.add(new_location)
        db.session.commit()
        
        return redirect(url_for('settings'))
    
    # 获取所有位置，按order和id排序
    locations = Location.query.order_by(Location.order_id, Location.id).all()
    return render_template('settings.html', locations=locations)

@app.route('/settings/location/edit/<int:id>', methods=['GET', 'POST'])
def edit_location(id):
    location = Location.query.get_or_404(id)
    if request.method == 'POST':
        location_name = request.form['location_name']
        order_id = int(request.form['order_id'])
        
        # 检查位置名称是否已存在（排除当前位置）
        existing_location = Location.query.filter_by(name=location_name).filter(Location.id != id).first()
        if existing_location:
            locations = Location.query.order_by(Location.order_id, Location.id).all()
            return render_template('settings.html', error='位置名称已存在，请使用其他名称', locations=locations)
        
        location.name = location_name
        location.order_id = order_id
        db.session.commit()
        return redirect(url_for('settings'))
    # 获取所有位置，按order和id排序
    locations = Location.query.order_by(Location.order_id, Location.id).all()
    return render_template('settings.html', edit_location=location, locations=locations)

@app.route('/settings/location/delete/<int:id>')
def delete_location(id):
    location = Location.query.get_or_404(id)
    db.session.delete(location)
    db.session.commit()
    return redirect(url_for('settings'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5002)