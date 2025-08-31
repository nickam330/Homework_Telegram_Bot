import sqlalchemy
import random
import sqlalchemy as sq
from sqlalchemy import select, not_, PrimaryKeyConstraint, and_
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()


class Base_dictionary(Base):
    __tablename__ = "base_dictionary"

    word_id = sq.Column(sq.Integer, primary_key=True)
    russian_word = sq.Column(sq.String(length=50), unique=True)
    english_word = sq.Column(sq.String(length=50), nullable=False)
    type = sq.Column(sq.Integer, nullable=False, default=0)


class Added_words(Base):
    __tablename__ = "added_words"

    id_added_word = sq.Column(sq.Integer, primary_key=True)
    word_id = sq.Column(sq.Integer, sq.ForeignKey("base_dictionary.word_id"), nullable=False)
    user_id = sq.Column(sq.Integer, nullable=False)

    word = relationship(Base_dictionary, backref="added_words")


class Deleted_words(Base):
    __tablename__ = "deleted_words"

    word_id = sq.Column(sq.Integer, sq.ForeignKey("base_dictionary.word_id"),nullable=False)
    user_id = sq.Column(sq.Integer, nullable=False)
    word = relationship(Base_dictionary, backref="deleted_words")

    __table_args__ = (PrimaryKeyConstraint("word_id", "user_id"),)


class Users_id(Base):
    __tablename__ = "users_id"

    user_id_id = sq.Column(sq.Integer, primary_key=True)
    user_id = sq.Column(sq.Integer, nullable=False)


def create_tables(engine):
    Base.metadata.create_all(engine)

def take_user_dict(user_id):
    not_in_result_list = []
    q1 = session.query(Added_words.word_id).filter(not_(Added_words.user_id == user_id))
    q2 = session.query(Deleted_words.word_id).filter(Deleted_words.user_id == user_id)
    for id in q1:
        not_in_result_list.append(id.word_id)
    for id in q2:
        not_in_result_list.append(id.word_id)
    sub_s = select(Base_dictionary.word_id).filter(Base_dictionary.word_id.in_(not_in_result_list)).scalar_subquery()
    main_s = select(Base_dictionary).filter(not_(Base_dictionary.word_id.in_(sub_s)))
    query = session.scalars(main_s).all()
    return query


def take_words(uid):
    result_value = []
    i = 0
    query = take_user_dict(uid)
    result_string = random.choice(query)
    result_value += [result_string.russian_word, result_string.english_word]
    while i != 3:
        random_string = random.choice(query)
        if random_string != result_string:
            result_value.append(random_string.english_word)
            i += 1

    result_value.append(result_string.word_id)
    return result_value


def add_users(user_id):
    session.add(Users_id(user_id=user_id))
    session.commit()


def take_known_users():
    result_value = []
    result = session.query(Users_id).all()
    for user in result:
        result_value.append(user.user_id)
    return result_value


def deleting_word(word_id, user_id):
    query = take_user_dict(user_id)
    if len(query) > 4:
        query = session.query(Deleted_words).filter(and_(
                Deleted_words.word_id == word_id, Deleted_words.user_id == user_id))
        query2 = session.query(Base_dictionary).filter(Base_dictionary.word_id == word_id).first()
        if not query.first():
            session.add(Deleted_words(word_id=word_id, user_id=user_id))
            session.commit()
        if query2.type == 0:
            session.query(Added_words).filter(Added_words.word_id == word_id).delete()
            session.query(Deleted_words).filter(Deleted_words.word_id == word_id).delete()
            session.query(Base_dictionary).filter(Base_dictionary.word_id == word_id).delete()
            session.commit()
    else:
        return 'Нельзя удалить слово, потому что в словаре не может быть меньше 4 слов'
    session.commit()


def add_words(user_id, word_in_r, word_in_n):
    find_id = session.query(Base_dictionary).filter(Base_dictionary.russian_word == word_in_r).first()
    if find_id:
        query = session.query(Added_words).filter(and_(
                Added_words.word_id == find_id.word_id, Added_words.user_id == user_id)).first()
        if query:
            return 'Слово уже есть в словаре'
        else:
            session.add(Added_words(word_id=find_id.word_id, user_id=user_id))
            session.commit()
    else:
        session.add(Base_dictionary(russian_word=word_in_r, english_word=word_in_n))
        session.commit()
        find_id1 = session.query(Base_dictionary).filter(Base_dictionary.russian_word == word_in_r).first()
        session.add(Added_words(word_id=find_id1.word_id, user_id=user_id))
        session.commit()


DSN = "postgresql://postgres:1221@localhost:5432/dictionary"
engine = sqlalchemy.create_engine(DSN)
create_tables(engine)


Session = sessionmaker(bind=engine)
session = Session()


base_words = [
    Base_dictionary(russian_word="Он", english_word="He", type=1),
    Base_dictionary(russian_word="Она", english_word="She", type=1),
    Base_dictionary(russian_word="Оно", english_word="It", type=1),
    Base_dictionary(russian_word="Красный", english_word="Red", type=1),
    Base_dictionary(russian_word="Синий", english_word="Blue", type=1),
    Base_dictionary(russian_word="Зелёный", english_word="Green", type=1),
    Base_dictionary(russian_word="Река", english_word="River", type=1),
    Base_dictionary(russian_word="Гора", english_word="Mountain", type=1),
    Base_dictionary(russian_word="Небо", english_word="Sky", type=1),
    Base_dictionary(russian_word="Земля", english_word="Land", type=1)
]

words_to_add = []
for word in base_words:
    existing_word = session.query(Base_dictionary).filter_by(russian_word=word.russian_word).first()
    if existing_word is None:
        words_to_add.append(word)

if words_to_add:
    session.add_all(base_words)

session.commit()