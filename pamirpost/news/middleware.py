class FreshHTMLMiddleware:
    """HTML must always be revalidated so cache-busted static (?v=...) reach
    the visitor's browser immediately; otherwise an old cached page keeps
    loading stale JS/CSS (e.g. the back-to-top button 'not appearing').
    Static assets themselves stay cached thanks to the ?v= version param."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        ctype = response.get('Content-Type', '')
        if ctype.startswith('text/html'):
            response['Cache-Control'] = 'no-cache'
        return response
