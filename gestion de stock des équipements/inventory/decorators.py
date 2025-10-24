from functools import wraps
from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required

def preserve_session_page(view_func):
    """
    Decorator to preserve session and page state for protected views
    """
    @wraps(view_func)
    @login_required
    def wrapped(request, *args, **kwargs):
        tab_id = request.GET.get('tab_id') or request.POST.get('tab_id') or request.META.get('HTTP_X_TAB_ID')
        
        # If no tab_id is present, check if we have a stored page for any tab
        if not tab_id and request.user.is_authenticated:
            stored_pages = {k: v for k, v in request.session.items() if k.startswith('last_page_')}
            if stored_pages:
                # Find the most recent tab's page
                last_tab = sorted(stored_pages.items(), key=lambda x: x[1])[0][0].replace('last_page_', '')
                return redirect(f"{request.path}?tab_id={last_tab}")
        
        # Store current page in session for this tab if authenticated
        if tab_id and request.user.is_authenticated:
            request.session[f'last_page_{tab_id}'] = request.path
            
        return view_func(request, *args, **kwargs)
    
    return wrapped
