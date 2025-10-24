from django.db.models import Count, Q
from .models import StockItem

def stock_stats(request):
    """Global context for stock statistics"""
    if not request.user.is_authenticated:
        return {}
        
    stats = StockItem.objects.aggregate(
        en_stock=Count('id', filter=Q(status='En stock')),
        stock_bas=Count('id', filter=Q(status='Stock bas')),
        rupture=Count('id', filter=Q(status='En rupture de stock'))
    )
    
    return {
        'en_stock_count': stats['en_stock'],
        'stock_bas_count': stats['stock_bas'], 
        'rupture_count': stats['rupture']
    }
