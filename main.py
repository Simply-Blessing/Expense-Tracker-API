from flask import Flask,request,Response
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import json, pycountry
from flask_jwt_extended import create_access_token, get_jwt_identity,jwt_required,JWTManager,create_refresh_token
from datetime import timedelta,datetime
from flask_limiter import Limiter 
from flask_limiter.util import get_remote_address


app = Flask(__name__)
app.config['TESTING'] = False
limiter = Limiter(key_func=get_remote_address, default_limits=["5 per minute"])

# only enabled when testing 
if app.config.get("TESTING"):
    limiter.init_app(app)

app.config['SQLALCHEMY_DATABASE_URI'] ='sqlite:///data.db'
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_TOKEN_LOCATION"] = ["headers"] # we are using API so headers not cookies
app.config["JWT_SECRET_KEY"] = "supersecretkey" 
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(days=30)

db = SQLAlchemy(app)
jwt = JWTManager(app)

class Users(db.Model):
    id  = db.Column(db.Integer, primary_key = True)
    name = db.Column(db.String(250),nullable=False)
    password = db.Column(db.String(250),nullable=False)
    email = db.Column(db.String(250),unique=True,nullable=False)
    expenses = db.relationship('Expenses', backref='user', lazy=True)

class Expenses(db.Model):
    id = db.Column(db.Integer,primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    category = db.Column(db.String(80))
    description = db.Column(db.String(80))
    createdat = db.Column(db.DateTime,server_default=db.func.now())
    updatedat = db.Column(db.DateTime,server_default=db.func.now(),onupdate=db.func.now())
    amount = db.Column(db.Float)
    currency = db.Column(db.String(10))

def json_response(data, status=200):
    return Response(
        json.dumps(data,indent=4),
        status=status,
        mimetype='application/json'
    )

# user registration
@app.route('/register', methods=['POST'])
def user_registration():
    data = request.get_json()
    name = data.get("name")
    password = data.get("password")
    email = data.get("email")
    if not all([name,password,email]):
        return json_response({"message":"Missing required fields"},status=400)
    if Users.query.filter_by(email=email).first():
        return json_response({"message":"Email registered"},status=409)
    hashed_password = generate_password_hash(password,method="pbkdf2:sha256")
    new_user = Users(name=name,password=hashed_password,email=email)
    db.session.add(new_user)
    db.session.commit()
    token = create_access_token(identity=str(new_user.id))
    refresh_token = create_refresh_token(identity=str(new_user.id))
    return json_response({"token":token,"refresh_token": refresh_token})


# @limiter.limit("5 per minute")
@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    password = data.get("password")
    email = data.get("email")
        
    user = Users.query.filter_by(email=email).first()
          
    if user and check_password_hash(user.password,password):
        access_token = create_access_token(identity=str(user.id))
        return json_response({"token": access_token})
    else:
        return json_response({
            "message":"Invalid login details"
        },status=401)


@app.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    return json_response({"message": "logout successful"})

@app.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)  
def refresh():
    current_user_id = int(get_jwt_identity())
    new_access_token = create_access_token(identity=current_user_id)
    return json_response({"access_token": new_access_token})

@app.route('/expenses/<id>',methods=['GET'])
@jwt_required()
def single_expense(id):
    current_user_id = int(get_jwt_identity())
    task = Expenses.query.get(id)
    if not task or task.user_id != current_user_id:
        return json_response({"message":"Not Found"}, status=404)
    return json_response({
        "id":task.id,
        "description":task.description,
        "createdat":task.createdat.isoformat(),
        "updatedat":task.updatedat.isoformat(),
        "amount":task.amount,
        "currency":task.currency
    })

@app.route('/expenses',methods=['POST'])
@jwt_required()
@limiter.limit("10 per minute")
def new_expense():
    data = request.get_json()
    if not data:
        return json_response({"message":"Missing JSON body"},status=400)

    description = data.get("description","")
    amount = data.get("amount")
    currency = data.get("currency","DKK").upper()

    if not description:
        return json_response({"message":"Description is required"},status=400)
    try: 
        amount = float(data.get("amount"))
    except (ValueError, TypeError):
        return json_response({"message":"Amount is required"},status=400)
    if not pycountry.currencies.get(alpha_3=currency):
        return json_response({"message":"Invalid currency"},status=400)

    current_user_id = int(get_jwt_identity())
    category = data.get("category","Others")
    expense = Expenses(
        user_id=current_user_id,
        category = category,
        description=description,
        amount=amount,
        currency=currency
    )
    db.session.add(expense)
    db.session.commit()
    output = {
        'id':expense.id,
        'description':expense.description,
        'amount':expense.amount,
        'currency':expense.currency,
        'createdat': expense.createdat.isoformat(),
        'updatedat': expense.updatedat.isoformat()
    }
    return json_response(output,status=201)


@app.route('/expenses/<id>',methods=['PUT'])
@jwt_required()
def update_expenses(id):
    expense = Expenses.query.get(id)
    if not expense:
        return json_response({"message":"Expense not found"},status=404)
    current_user_id = int(get_jwt_identity())
    if expense.user_id != current_user_id:
        return json_response({
            "message":"Forbidden"
        }, status=403)
    updated_expense = request.get_json()
    if 'description' in updated_expense:
        expense.description = updated_expense['description']
    if 'category' in updated_expense:
        expense.category = updated_expense['category']
    if 'currency' in updated_expense:
        currency = updated_expense['currency'].upper()
        if not pycountry.currencies.get(alpha_3=currency):
            return json_response({"message":"Invalid currency"},status=400)
        expense.currency = currency
    if 'amount' in updated_expense:
        try:
            expense.amount = float(updated_expense['amount'])
        except (ValueError, TypeError):
            return json_response({"message":"Amount must be a number"},status=400)
    db.session.commit()
    output={
       'id':expense.id,
        'description': expense.description,
        'amount': expense.amount,
        'createdat': expense.createdat.isoformat(),
        'updatedat': expense.updatedat.isoformat(),
        'currency': expense.currency
    }
    return json_response(output)
    
@app.route('/expenses/<id>',methods=['DELETE'])
@jwt_required()
def delete_expenses(id):
    expense = Expenses.query.get(id)
    if not expense:
        return json_response({"message":"Expense not found"},status=404)
    current_user_id = int(get_jwt_identity())
    if expense.user_id != current_user_id:
        return json_response({
            "message":"Forbidden"
        }, status=403)

    db.session.delete(expense)
    db.session.commit()
    return json_response({"message": "Expense deleted successfully"}, status=200)


@app.route('/expenses',methods=['GET'])
@jwt_required()
@limiter.limit("10 per minute")
def get_expenses():
    current_user_id = int(get_jwt_identity())
    description_filter = request.args.get("description",None)
    sort_order = request.args.get("sort","asc")
    filter_type = request.args.get("filter")
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    
    today = datetime.today()

    if filter_type == "past_week":
        start_date = today - timedelta(days=7)
    elif filter_type == "past_month":
        start_date = today - timedelta(days=30)
    elif filter_type == "past_3_months":
        start_date = today - timedelta(days=90)
    elif filter_type == "custom" and start_date and end_date:
        start_date = datetime.fromisoformat(start_date)
        end_date = datetime.fromisoformat(end_date)

    expense_query = Expenses.query.filter_by(user_id=current_user_id)

    if start_date:
        expense_query = expense_query.filter(
            Expenses.createdat >= start_date,
            Expenses.createdat <= (end_date or today)
        )
    if description_filter:
        expense_query = expense_query.filter(Expenses.description.contains(description_filter))
    
    if sort_order=="desc":
        expense_query = expense_query.order_by(Expenses.amount.desc())
    else:
        expense_query = expense_query.order_by(Expenses.amount.asc())

    expense_dict = []
    for expense in expense_query.all():
        expense_dict.append({
            "category": expense.category,
            "id": expense.id,
            "description": expense.description,
            "amount":expense.amount,
            "currency":expense.currency,
            "createdat":expense.createdat.isoformat(),
            "updatedat":expense.updatedat.isoformat()
        })        
    return json_response(expense_dict)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        app.run(debug=True)
