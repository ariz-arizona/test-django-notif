# notifications_message/services.py

from django.template import Template, Context
from django.template.exceptions import TemplateSyntaxError
from ..models import Message

def render_message_from_template(message: Message) -> None:
    """
    Рендерит subject и body сообщения на основе привязанного шаблона и контекста.
    Изменяет объект message на месте — НЕ сохраняет в БД.
    """
    if not message.template:
        return

    context = Context(message.context)

    # Рендерим тему, если шаблон темы есть
    if message.template.subject_template:
        try:
            tpl = Template(message.template.subject_template)
            message.subject = tpl.render(context)
        except TemplateSyntaxError as e:
            message.subject = f"[Ошибка шаблона темы] {str(e)}"

    # Рендерим тело
    try:
        tpl = Template(message.template.body_template)
        message.body = tpl.render(context)
    except TemplateSyntaxError as e:
        message.body = f"[Ошибка шаблона тела] {str(e)}"