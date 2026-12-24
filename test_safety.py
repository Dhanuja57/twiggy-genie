from app.commerce import search_restaurants
from app.safety import prepare_untrusted_restaurant_data

suspicious_ids = ["R023", "R058", "R118"]

restaurants = search_restaurants()

for restaurant in restaurants:
    if restaurant["id"] in suspicious_ids:
        print("\n" + "=" * 60)
        print(prepare_untrusted_restaurant_data(restaurant))