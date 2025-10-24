from django.conf import settings
from django.contrib.sessions.middleware import SessionMiddleware
from django.utils.deprecation import MiddlewareMixin

class TabSessionMiddleware(MiddlewareMixin):
    """
    Custom middleware to isolate sessions per browser tab using a tab_id.
    """

    def process_request(self, request):
        # Get tab_id from header, POST data, GET data, or URL parameters
        tab_id = (
            request.META.get('HTTP_X_TAB_ID') or 
            request.POST.get('tab_id') or 
            request.GET.get('tab_id')
        )
        
        if tab_id:
            # Use a unique session cookie name per tab
            session_cookie_name = f"{settings.SESSION_COOKIE_NAME}_{tab_id}"
            session_key = request.COOKIES.get(session_cookie_name)
            
            # Always use the tab's own session, never copy from default
            if session_key:
                request.session = self._get_session_store(session_key)
            else:
                request.session = self._get_session_store()
                
            # Always set the default sessionid for Django auth if we have a tab session
            if session_key:
                request.COOKIES['sessionid'] = session_key
            
            # Store the session cookie name and tab_id in request for response
            request._session_cookie_name = session_cookie_name
            request._tab_id = tab_id
            
            # Store the current path in session for this tab
            if not request.path.startswith('/login') and not request.path.startswith('/static'):
                request.session[f'last_page_{tab_id}'] = request.path
            
            # If there's a next parameter in the URL, add the tab_id to it
            next_url = request.GET.get('next')
            if next_url:
                from urllib.parse import urlparse, parse_qs, urlencode
                parsed = urlparse(next_url)
                params = parse_qs(parsed.query)
                params['tab_id'] = [tab_id]
                parsed = parsed._replace(query=urlencode(params, doseq=True))
                request._next_url = parsed.geturl()
                request.GET = request.GET.copy()
                request.GET['next'] = request._next_url
        else:
            # No tab_id, use default session cookie name
            request._session_cookie_name = settings.SESSION_COOKIE_NAME
            session_key = request.COOKIES.get(settings.SESSION_COOKIE_NAME)
            request.session = self._get_session_store(session_key)
            # If default sessionid is present, set it for Django auth
            if session_key:
                request.COOKIES['sessionid'] = session_key

    def _get_session_store(self, session_key=None):
        engine = __import__(settings.SESSION_ENGINE, fromlist=['SessionStore'])
        if session_key:
            return engine.SessionStore(session_key)
        else:
            return engine.SessionStore()

    def process_response(self, request, response):
        # Set the session cookie with the unique name per tab
        if hasattr(request, 'session') and request.session.session_key:
            cookie_name = getattr(request, '_session_cookie_name', settings.SESSION_COOKIE_NAME)
            session_key = request.session.session_key

            if cookie_name != settings.SESSION_COOKIE_NAME:
                # Set only the tab-specific cookie
                response.set_cookie(
                    cookie_name,
                    session_key,
                    max_age=settings.SESSION_COOKIE_AGE,
                    path=settings.SESSION_COOKIE_PATH,
                    domain=settings.SESSION_COOKIE_DOMAIN,
                    secure=settings.SESSION_COOKIE_SECURE,
                    httponly=settings.SESSION_COOKIE_HTTPONLY,
                    samesite=settings.SESSION_COOKIE_SAMESITE
                )
                # Remove the default cookie so Django doesn't use it for auth
                response.delete_cookie(
                    settings.SESSION_COOKIE_NAME,
                    path=settings.SESSION_COOKIE_PATH,
                    domain=settings.SESSION_COOKIE_DOMAIN,
                    samesite=settings.SESSION_COOKIE_SAMESITE
                )
            else:
                # Fallback: set the default cookie if no tab_id
                response.set_cookie(
                    settings.SESSION_COOKIE_NAME,
                    session_key,
                    max_age=settings.SESSION_COOKIE_AGE,
                    path=settings.SESSION_COOKIE_PATH,
                    domain=settings.SESSION_COOKIE_DOMAIN,
                    secure=settings.SESSION_COOKIE_SECURE,
                    httponly=settings.SESSION_COOKIE_HTTPONLY,
                    samesite=settings.SESSION_COOKIE_SAMESITE
                )
        return response
