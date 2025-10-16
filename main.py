from flask import Flask, render_template, redirect, url_for, request
from flask_bootstrap import Bootstrap5
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Float
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, FloatField
from wtforms.validators import DataRequired
import requests
from dotenv import load_dotenv
import os

load_dotenv('my_secrets.env')
API_KEY = os.getenv('API_KEY')
API_LINK = os.getenv('API_LINK')
IMAGE_URL = os.getenv('IMAGE_URL')

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')

bootstrap = Bootstrap5(app)

# CREATE DB
class Base(DeclarativeBase):
  pass
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///movie-collection.db"
db = SQLAlchemy(model_class=Base)

db.init_app(app)

# CREATE TABLE
class Movie(db.Model) :
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    title : Mapped[str] = mapped_column(String(250), nullable=False, unique = True)
    year : Mapped[int] = mapped_column(Integer)
    description : Mapped[str] = mapped_column(String(250), nullable=False)
    rating : Mapped[float] = mapped_column(Float, nullable=True)
    ranking : Mapped[int] = mapped_column(Integer, nullable=True)
    review : Mapped[str] = mapped_column(String(250), nullable=True)
    img_url : Mapped[str] = mapped_column(String(2004))


with app.app_context():
    db.create_all()

# with app.app_context() :
#     new_movie = Movie(
#         title="Phone Booth",
#         year=2002,
#         description="Publicist Stuart Shepard finds himself trapped in a phone booth, pinned down by an extortionist's sniper rifle. Unable to leave or receive outside help, Stuart's negotiation with the caller leads to a jaw-dropping climax.",
#         rating=7.3,
#         ranking=10,
#         review="My favourite character was the caller.",
#         img_url="https://image.tmdb.org/t/p/w500/tjrX2oWRCM3Tvarz38zlZM7Uc10.jpg"
#     )
#     db.session.add(new_movie)
#     db.session.commit()

class EditForm(FlaskForm):
    rating = FloatField('Your Rating Out of 10 (e.g. 7.5) :')
    review = StringField('Your Review')
    submit = SubmitField('Submit')

class AddMovie(FlaskForm) :
    title = StringField("Movie Title", validators=[DataRequired()])
    add = SubmitField("Add Movie")

@app.route("/")
def home():
    contents = db.session.execute(db.Select(Movie).order_by(Movie.rating)).scalars().all()
    for i in range(len(contents)):
        contents[i].ranking = len(contents) - i
    db.session.commit()
    return render_template("index.html", movies=contents)

@app.route("/edit", methods=["GET", "POST"])
def edit():
    form = EditForm()
    movie_id = request.args.get("id")
    movie_content = db.get_or_404(Movie, movie_id)
    if form.validate_on_submit() :
        movie_content.rating = form.rating.data
        movie_content.review = form.review.data
        db.session.commit()
        return redirect(url_for('home'))
    else :
        return render_template("edit.html", movie=movie_content, form=form)

@app.route('/delete', methods=["GET", "POST"])
def delete():
    movie_id = request.args.get("id")
    movie_to_delete = db.get_or_404(Movie, movie_id)
    db.session.delete(movie_to_delete)
    db.session.commit()
    return redirect(url_for('home'))

@app.route('/add-movie', methods=["GET", "POST"])
def add() :
    form=AddMovie()
    if form.validate_on_submit() :
        movie_name = form.title.data
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        }
        params = {
            "query": f"{movie_name}"
        }
        response = requests.get(f"{API_LINK}", headers=headers, params=params)
        datas = response.json()["results"]
        print(datas)
        return render_template("select.html", response=datas)
    else :
        return render_template('add.html', form=form)

@app.route("/selected")
def selected() :
    release_date = str(request.args.get('year'))
    with app.app_context() :
        new_movie = Movie(
            title = f"{request.args.get('title')}",
            year = f"{release_date.split('-')[0]}",
            description = f"{request.args.get('description')}",
            img_url = f"{IMAGE_URL}{request.args.get('url')}"
        )
        db.session.add(new_movie)
        db.session.commit()
        movie = db.session.execute(db.select(Movie).where(Movie.title == request.args.get('title'))).scalar()
    return redirect(url_for('edit', id=movie.id))


if __name__ == '__main__':
    app.run(debug=True, port=5002)
