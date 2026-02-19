from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import (
    StringField,
    PasswordField,
    SubmitField,
    FloatField,
    SelectField,
    HiddenField,
    BooleanField,
)
from wtforms.validators import DataRequired, Length, NumberRange


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6, max=128)])
    submit = SubmitField("Login")


class AddJudgeForm(FlaskForm):
    full_name = StringField("Judge Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    username = StringField("Judge Username", validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField("Judge Password", validators=[DataRequired(), Length(min=6, max=128)])
    submit = SubmitField("Add Judge")


class AddAdminForm(FlaskForm):
    username = StringField("Admin Username", validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField("Admin Password", validators=[DataRequired(), Length(min=6, max=128)])
    submit = SubmitField("Add Admin")


class AddContestantForm(FlaskForm):
    name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    number = StringField("Contestant Number", validators=[DataRequired(), Length(min=1, max=20)])
    gender = SelectField("Gender", choices=[("Female", "Female"), ("Male", "Male")], validators=[DataRequired()])
    photo = FileField(
        "Contestant Photo",
        validators=[FileRequired(), FileAllowed(["jpg", "jpeg", "png"], "Images only.")],
    )
    submit = SubmitField("Add Contestant")


class AddCriterionForm(FlaskForm):
    name = StringField("Criteria Name", validators=[DataRequired(), Length(min=2, max=120)])
    weight = FloatField("Weight", validators=[NumberRange(min=0, max=100)])
    submit = SubmitField("Add Criteria")


class AddEventForm(FlaskForm):
    title = StringField("Event Title", validators=[DataRequired(), Length(min=2, max=120)])
    submit = SubmitField("Add Event")


class AddCompetitionForm(FlaskForm):
    title = StringField("Competition Title", validators=[DataRequired(), Length(min=2, max=120)])
    event_id = SelectField("Event", coerce=int, validators=[DataRequired()])
    submit = SubmitField("Add Competition")


class JudgeScoreForm(FlaskForm):
    contestant_id = HiddenField(validators=[DataRequired()])
    criterion_id = HiddenField(validators=[DataRequired()])
    value = FloatField(
        "Score",
        validators=[DataRequired(), NumberRange(min=0, max=10, message="Score must be between 0 and 10.")],
    )
    submit = SubmitField("Submit Score")


class ResetDbForm(FlaskForm):
    submit = SubmitField("Reset Database")


class ResultsGroupingForm(FlaskForm):
    enable_grouping = BooleanField("Group results into Primary and Intermediate")
    submit = SubmitField("Save Settings")
