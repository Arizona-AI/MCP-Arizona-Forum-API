import os
from typing import Any
from mcp.server.fastmcp import FastMCP
from arizona_forum_async.api import ArizonaAPI

mcp = FastMCP("ArizonaForumServer")
_api_instance = None

async def get_api() -> ArizonaAPI:
    global _api_instance
    if _api_instance and _api_instance._session and not _api_instance._session.closed:
        return _api_instance

    cookie_env = os.environ.get("ARIZONA_FORUM_COOKIE", "")
    if not cookie_env:
        raise ValueError("Переменная окружения ARIZONA_FORUM_COOKIE не задана. Авторизация на форуме невозможна.")

    cookie_dict = {}
    for item in cookie_env.split(";"):
        if "=" in item:
            k, v = item.strip().split("=", 1)
            cookie_dict[k] = v

    user_agent = os.environ.get(
        "ARIZONA_USER_AGENT", 
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    )

    _api_instance = ArizonaAPI(user_agent=user_agent, cookie=cookie_dict)
    await _api_instance.connect(do_bypass=True)
    return _api_instance


def obj_to_dict(obj) -> Any:
    if obj is None:
        return None
    if isinstance(obj, (int, float, str, bool)):
        return obj
    if isinstance(obj, (list, tuple, set)):
        return [obj_to_dict(i) for i in obj]
    if isinstance(obj, dict):
        return {k: obj_to_dict(v) for k, v in obj.items()}
    if hasattr(obj, "__dict__"):
        d = dict(obj.__dict__)
        d.pop("API", None)
        return {k: obj_to_dict(v) for k, v in d.items()}
    return str(obj)


@mcp.tool()
async def get_member_info(user_id: int = None) -> Any:
    """
    Получает информацию о профиле пользователя на форуме.
    Если user_id не передан, вернет информацию о ТЕКУЩЕМ авторизованном пользователе.
    В ответе содержатся: роли, аватар, кол-во сообщений, реакций и статистика.
    """
    try:
        api = await get_api()
        if user_id:
            member = await api.get_member(user_id)
        else:
            member = await api.get_current_member()
        return obj_to_dict(member)
    except Exception as e:
        return f"Ошибка при получении пользователя: {e}"


@mcp.tool()
async def search_members(nickname: str) -> Any:
    """
    Выполняет поиск пользователей форума по никнейму (или его части).
    Возвращает список подходящих аккаунтов с их ID.
    """
    try:
        api = await get_api()
        results = await api.search_members(nickname)
        return {"results": obj_to_dict(results)}
    except Exception as e:
        return f"Ошибка при поиске пользователей: {e}"


@mcp.tool()
async def manage_member(user_id: int, action: str) -> Any:
    """
    Выполняет действие по отношению к пользователю (подписка/игнор).
    Аргумент action должен быть: 'follow' (подписаться) или 'ignore' (добавить в игнор).
    """
    try:
        api = await get_api()
        if action == 'follow':
            await api.follow_member(user_id)
        elif action == 'ignore':
            await api.ignore_member(user_id)
        else:
            return f"Неизвестное действие: {action}"
        return f"Действие '{action}' для пользователя {user_id} успешно выполнено."
    except Exception as e:
        return f"Ошибка при выполнении '{action}': {e}"

@mcp.tool()
async def get_category_info(category_id: int, include_stats: bool = False, stat_duration: str = 'week') -> Any:
    """
    Получает базовую информацию о разделе/категории форума по её ID.
    Если include_stats=True, также соберет глубокую статистику (может занять время).
    stat_duration может быть: 'day', 'week', 'month', 'year'.
    """
    try:
        api = await get_api()
        cat = await api.get_category(category_id)
        result = obj_to_dict(cat)
        if include_stats:
            stats = await api.get_category_statistics_threads(category_id, stat_duration)
            result['statistics'] = stats
        return result
    except Exception as e:
        return f"Ошибка при получении категории: {e}"


@mcp.tool()
async def get_category_threads(category_id: int, page: int = 1) -> Any:
    """
    Считывает список тем (закрепленных и обычных) в указанной категории форума на заданной странице.
    Возвращает подробную информацию: авторы, даты, статусы закрытия.
    """
    try:
        api = await get_api()
        threads = await api.get_thread_category_detail(category_id, page)
        return {"category_id": category_id, "page": page, "threads": obj_to_dict(threads)}
    except Exception as e:
        return f"Ошибка при чтении тем категории: {e}"

@mcp.tool()
async def create_thread(category_id: int, title: str, message_html: str, discussion_type: str = 'discussion') -> Any:
    """
    Создает новую тему (топик) в выбранном разделе форума.
    Аргументы:
    - category_id: ID раздела.
    - title: Заголовок новой темы.
    - message_html: Текст содержимого (поддерживается HTML/BB-Code).
    - discussion_type: Обычно 'discussion'.
    """
    try:
        api = await get_api()
        await api.create_thread(category_id, title, message_html, discussion_type)
        return "Тема успешно создана!"
    except Exception as e:
        return f"Ошибка при создании темы: {e}"


@mcp.tool()
async def get_thread_info(thread_id: int, fetch_all_posts_ids: bool = False) -> Any:
    """
    Получает полную мета-информацию о теме (автор, контент первого поста, статус).
    Если fetch_all_posts_ids=True, загрузит список ID всех ответов в этой теме со всех страниц.
    """
    try:
        api = await get_api()
        thread = await api.get_thread(thread_id)
        result = obj_to_dict(thread)
        if fetch_all_posts_ids:
            posts = await api.get_all_thread_posts(thread_id)
            result['all_posts_ids'] = posts
        return result
    except Exception as e:
        return f"Ошибка при получении информации о теме: {e}"


@mcp.tool()
async def get_thread_posts(thread_id: int, page: int = 1) -> Any:
    """
    Возвращает ID всех сообщений (постов) в теме на конкретной странице.
    Для чтения самих сообщений используйте get_post_info для каждого ID.
    """
    try:
        api = await get_api()
        posts = await api.get_thread_posts(thread_id, page)
        return {"thread_id": thread_id, "page": page, "post_ids": posts}
    except Exception as e:
        return f"Ошибка при чтении ответов темы: {e}"


@mcp.tool()
async def answer_thread(thread_id: int, message_html: str) -> Any:
    """
    Отправляет ответ (публикует сообщение) в существующую тему.
    Поддерживает HTML и BB-Коды.
    """
    try:
        api = await get_api()
        await api.answer_thread(thread_id, message_html)
        return f"Ответ в тему {thread_id} успешно отправлен."
    except Exception as e:
        return f"Ошибка при отправке ответа: {e}"


@mcp.tool()
async def manage_thread_status(thread_id: int, action: str, reason: str = "Решение администратора", title: str = None) -> Any:
    """
    Универсальный инструмент для управления метаданными и статусом темы.
    Возможные action:
    - 'close': Закрыть/открыть тему (переключатель).
    - 'pin': Закрепить/открепить тему.
    - 'delete': Удалить тему (используется аргумент reason).
    - 'edit_title': Изменить заголовок темы (обязателен аргумент title).
    """
    try:
        api = await get_api()
        if action == 'close':
            await api.close_thread(thread_id)
        elif action == 'pin':
            await api.pin_thread(thread_id)
        elif action == 'delete':
            await api.delete_thread(thread_id, reason=reason)
        elif action == 'edit_title':
            if not title: return "Для edit_title требуется указать новый title."
            await api.edit_thread_info(thread_id, title=title)
        else:
            return f"Неизвестное действие: {action}"
        return f"Действие '{action}' успешно применено к теме {thread_id}."
    except Exception as e:
        return f"Ошибка управления темой: {e}"

@mcp.tool()
async def get_post_info(post_id: int, include_bbcode: bool = False) -> Any:
    """
    Читает содержимое конкретного сообщения (поста) по его ID.
    Если include_bbcode=True, конвертирует HTML поста обратно в чистый BB-Code.
    """
    try:
        api = await get_api()
        post = await api.get_post(post_id)
        result = obj_to_dict(post)
        if include_bbcode and post and post.thread:
            bbcode = await api.get_post_bbcode(post.thread.id, post.id)
            result['bbcode'] = bbcode
        return result
    except Exception as e:
        return f"Ошибка при получении поста: {e}"


@mcp.tool()
async def manage_post(post_id: int, action: str, message_html: str = None, reason: str = None, reaction_id: int = 1) -> Any:
    """
    Управляет конкретным сообщением на форуме.
    Возможные action:
    - 'edit': Изменить текст поста (требуется message_html).
    - 'delete': Удалить пост (требуется reason).
    - 'react': Поставить реакцию (reaction_id: 1-Лайк, 7-Дизлайк и т.д.).
    - 'bookmark': Добавить пост в закладки.
    """
    try:
        api = await get_api()
        if action == 'edit':
            await api.edit_post(post_id, message_html)
        elif action == 'delete':
            await api.delete_post(post_id, reason=reason or "Удалено")
        elif action == 'react':
            await api.react_post(post_id, reaction_id)
        elif action == 'bookmark':
            await api.bookmark_post(post_id)
        else:
            return f"Неизвестное действие: {action}"
        return f"Действие '{action}' успешно выполнено для поста {post_id}."
    except Exception as e:
        return f"Ошибка при управлении постом: {e}"


@mcp.tool()
async def manage_profile_wall(member_id: int, action: str, message_html: str = None, post_id: int = None) -> Any:
    """
    Взаимодействие со стеной профиля пользователя.
    Возможные action:
    - 'read': Прочитать стену (возвращает список ID постов на стене).
    - 'write': Написать сообщение на стену (требуется message_html).
    - 'delete': Удалить сообщение со стены (требуется post_id).
    - 'comment': Оставить комментарий к сообщению на стене (требуются post_id и message_html).
    """
    try:
        api = await get_api()
        if action == 'read':
            posts = await api.get_profile_messages(member_id)
            return {"profile_posts": posts}
        elif action == 'write':
            await api.add_profile_message(member_id, message_html)
            return "Сообщение отправлено на стену."
        elif action == 'delete':
            await api.delete_profile_post(post_id, reason="Очистка")
            return "Сообщение со стены удалено."
        elif action == 'comment':
            await api.comment_profile_post(post_id, message_html)
            return "Комментарий оставлен."
        else:
            return "Неизвестное действие."
    except Exception as e:
        return f"Ошибка при работе со стеной профиля: {e}"

@mcp.tool()
async def search_forum_threads(query: str, author_name: str = None) -> Any:
    """
    Осуществляет поиск по всему форуму. Ищет темы по ключевому запросу.
    Можно опционально указать имя автора (author_name) для сужения результатов.
    """
    try:
        api = await get_api()
        results = await api.search_threads(query=query, author=author_name)
        return {"results": obj_to_dict(results)}
    except Exception as e:
        return f"Ошибка поиска: {e}"


@mcp.tool()
async def get_notifications(mark_as_read: bool = False) -> Any:
    """
    Получает список текущих непрочитанных/прочитанных уведомлений аккаунта.
    Если mark_as_read=True, автоматически пометит все найденные уведомления как прочитанные.
    """
    try:
        api = await get_api()
        notifs = await api.get_notifications()
        if mark_as_read and notifs:
            ids = [int(n['id']) for n in notifs if n.get('id')]
            await api.mark_notifications_read(ids)
        return {"notifications": obj_to_dict(notifs)}
    except Exception as e:
        return f"Ошибка получения уведомлений: {e}"


@mcp.tool()
async def send_forum_form(form_id: int, data: dict) -> Any:
    """
    Заполняет и отправляет встроенную форму форума (например, заявки, анкеты).
    data должно быть словарем формата {"question[123]": "ответ"}.
    """
    try:
        api = await get_api()
        await api.send_form(form_id, data)
        return f"Форма {form_id} успешно отправлена."
    except Exception as e:
        return f"Ошибка отправки формы: {e}"


if __name__ == "__main__":
    mcp.run()