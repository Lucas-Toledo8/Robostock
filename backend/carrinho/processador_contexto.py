
from carrinho.views import _getCarId
from .models import Carrinho, CarItem


def contador(request):
    car_cont = 0
    if 'admin' in request.session:
       return {} 
    else:
        try: 
          carrinho = Carrinho.objects.filter(car_id=_getCarId(request))
          car_items = CarItem.objects.all().filter(carrinho=carrinho[:1])
          for car_item in car_items:
              car_cont += car_item.quantidade     
        except Carrinho.DoesNotExist:
            car_cont = 0

    return dict(car_cont=car_cont)