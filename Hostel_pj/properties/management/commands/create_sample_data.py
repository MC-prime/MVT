# properties/management/commands/create_sample_data.py
"""Create sample data for development: property types, demo users, listings."""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from properties.models import UserProfile, PropertyType, Property


class Command(BaseCommand):
    help = 'Seed the database with sample data for testing'

    def handle(self, *args, **options):
        self.stdout.write("Seeding sample data...")

        # Property categories
        types_data = [
            ('House', 'bi-house-door'), ('Apartment', 'bi-building'),
            ('Land', 'bi-geo'), ('Office', 'bi-briefcase'),
            ('Villa', 'bi-house-heart'), ('Warehouse', 'bi-box-seam'),
        ]
        types = []
        for name, icon in types_data:
            t, _ = PropertyType.objects.get_or_create(name=name, defaults={'icon': icon})
            types.append(t)

        # Demo agent
        agent, created = User.objects.get_or_create(username='agent_demo',
            defaults={'email': 'agent@demo.com', 'first_name': 'John', 'last_name': 'Agent'})
        if created:
            agent.set_password('demo1234')
            agent.save()
        profile, _ = UserProfile.objects.get_or_create(user=agent)
        profile.role = 'agent'
        profile.phone = '+237 699 000 001'
        profile.city = 'Douala'
        profile.is_verified = True
        profile.save()

        # Demo buyer
        buyer, created = User.objects.get_or_create(username='buyer_demo',
            defaults={'email': 'buyer@demo.com', 'first_name': 'Jane', 'last_name': 'Buyer'})
        if created:
            buyer.set_password('demo1234')
            buyer.save()
        profile, _ = UserProfile.objects.get_or_create(user=buyer)
        profile.city = 'Yaounde'
        profile.save()

        # Demo admin
        admin_user, created = User.objects.get_or_create(username='admin_demo',
            defaults={'email': 'admin@demo.com', 'first_name': 'Admin', 'last_name': 'User', 'is_staff': True, 'is_superuser': True})
        if created:
            admin_user.set_password('demo1234')
            admin_user.save()
        profile, _ = UserProfile.objects.get_or_create(user=admin_user)
        profile.role = 'admin'
        profile.save()

        # Sample properties
        listings = [
            {'title': 'Modern 3-Bedroom House in Bonamoussadi', 'description': 'Beautiful modern house with spacious rooms, fully furnished kitchen, and large garden. Quiet neighborhood with easy access to amenities.', 'price': 45000000, 'location': 'Bonamoussadi', 'city': 'Douala', 'bedrooms': 3, 'bathrooms': 2, 'area_sqm': 180, 'type_idx': 0, 'amenities': 'Garden, Garage, Security, AC, Pool', 'lat': 4.0511, 'lng': 9.7679},
            {'title': 'Luxury Apartment in Bastos', 'description': 'Spacious luxury apartment in the heart of Bastos. Modern finishes, panoramic city views, 24/7 security.', 'price': 35000000, 'location': 'Bastos', 'city': 'Yaounde', 'bedrooms': 2, 'bathrooms': 2, 'area_sqm': 120, 'type_idx': 1, 'amenities': 'Elevator, Security, AC, Balcony, Parking', 'lat': 3.8480, 'lng': 11.4944},
            {'title': 'Commercial Land in Kotto', 'description': 'Prime commercial land in a rapidly developing area. Perfect for office buildings or retail.', 'price': 80000000, 'location': 'Kotto', 'city': 'Yaounde', 'bedrooms': 0, 'bathrooms': 0, 'area_sqm': 500, 'type_idx': 2, 'amenities': 'Road Access, Electricity, Water', 'lat': 3.8700, 'lng': 11.5100},
            {'title': 'Office Space in Akwa', 'description': 'Modern office in the business district. Meeting rooms and reception area included.', 'price': 2000000, 'location': 'Akwa', 'city': 'Douala', 'bedrooms': 0, 'bathrooms': 2, 'area_sqm': 80, 'type_idx': 3, 'amenities': 'Meeting Room, Reception, AC, Internet, Parking', 'lat': 4.0435, 'lng': 9.7043, 'is_for_rent': True},
            {'title': 'Beachfront Villa in Limbe', 'description': 'Stunning beachfront villa with direct ocean access. Private pool, modern kitchen, breathtaking views.', 'price': 120000000, 'location': 'Down Beach', 'city': 'Limbe', 'bedrooms': 5, 'bathrooms': 4, 'area_sqm': 350, 'type_idx': 4, 'amenities': 'Pool, Beach Access, Garden, Garage, Staff Quarters', 'lat': 4.2700, 'lng': 9.2100},
            {'title': 'Furnished Studio in Bonanjo', 'description': 'Cozy furnished studio for young professionals. Walking distance to shops and restaurants.', 'price': 500000, 'location': 'Bonanjo', 'city': 'Douala', 'bedrooms': 1, 'bathrooms': 1, 'area_sqm': 45, 'type_idx': 1, 'amenities': 'Furnished, AC, Internet, Security', 'lat': 4.0480, 'lng': 9.7050, 'is_for_rent': True},
        ]

        for d in listings:
            p, created = Property.objects.get_or_create(title=d['title'], defaults={
                'owner': agent, 'property_type': types[d['type_idx']], 'description': d['description'],
                'price': d['price'], 'location': d['location'], 'city': d['city'], 'country': 'Cameroon',
                'bedrooms': d['bedrooms'], 'bathrooms': d['bathrooms'], 'area_sqm': d['area_sqm'],
                'amenities': d['amenities'], 'latitude': d.get('lat'), 'longitude': d.get('lng'),
                'is_for_rent': d.get('is_for_rent', False), 'is_approved': True, 'status': 'available',
            })
            if created:
                self.stdout.write(f"  + {p.title}")

        self.stdout.write(self.style.SUCCESS(
            "\nDone! Credentials:\n"
            "  Agent: agent_demo / demo1234\n"
            "  Buyer: buyer_demo / demo1234\n"
            "  Admin: admin_demo / demo1234"
        ))
