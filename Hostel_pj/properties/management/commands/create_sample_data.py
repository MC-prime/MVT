# properties/management/commands/create_sample_data.py
"""
Management command to create sample data for development.
Generates: property types, sample users (agents/buyers),
and sample property listings.

Usage: python manage.py create_sample_data
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from properties.models import (
    Profile, PropertyType, Property, PropertyImage
)


class Command(BaseCommand):
    help = 'Create sample data for development and testing'

    def handle(self, *args, **options):
        self.stdout.write("Creating sample data...")

        # ============================================================
        # PROPERTY TYPES
        # Standard categories for the real estate platform.
        # ============================================================
        property_types = [
            {'name': 'House', 'icon': 'bi-house-door'},
            {'name': 'Apartment', 'icon': 'bi-building'},
            {'name': 'Land', 'icon': 'bi-geo'},
            {'name': 'Office', 'icon': 'bi-briefcase'},
            {'name': 'Villa', 'icon': 'bi-house-heart'},
            {'name': 'Warehouse', 'icon': 'bi-box-seam'},
        ]

        created_types = []
        for ptype_data in property_types:
            ptype, created = PropertyType.objects.get_or_create(
                name=ptype_data['name'],
                defaults={'icon': ptype_data['icon']}
            )
            created_types.append(ptype)
            if created:
                self.stdout.write(f"  Created type: {ptype.name}")

        # ============================================================
        # SAMPLE USERS
        # Create demo agents and buyers for testing.
        # ============================================================
        # Demo agent user
        agent_user, created = User.objects.get_or_create(
            username='agent_demo',
            defaults={
                'email': 'agent@demo.com',
                'first_name': 'John',
                'last_name': 'Agent',
            }
        )
        if created:
            agent_user.set_password('demo1234')
            agent_user.save()
            agent_user.profile.role = 'agent'
            agent_user.profile.phone = '+237 699 000 001'
            agent_user.profile.city = 'Douala'
            agent_user.profile.country = 'Cameroon'
            agent_user.profile.is_verified = True
            agent_user.profile.save()
            self.stdout.write(f"  Created agent: {agent_user.username}")

        # Demo buyer user
        buyer_user, created = User.objects.get_or_create(
            username='buyer_demo',
            defaults={
                'email': 'buyer@demo.com',
                'first_name': 'Jane',
                'last_name': 'Buyer',
            }
        )
        if created:
            buyer_user.set_password('demo1234')
            buyer_user.save()
            buyer_user.profile.role = 'buyer'
            buyer_user.profile.city = 'Yaounde'
            buyer_user.profile.save()
            self.stdout.write(f"  Created buyer: {buyer_user.username}")

        # Demo admin user
        admin_user, created = User.objects.get_or_create(
            username='admin_demo',
            defaults={
                'email': 'admin@demo.com',
                'first_name': 'Admin',
                'last_name': 'User',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            admin_user.set_password('demo1234')
            admin_user.save()
            admin_user.profile.role = 'admin'
            admin_user.profile.save()
            self.stdout.write(f"  Created admin: {admin_user.username}")

        # ============================================================
        # SAMPLE PROPERTIES
        # Create demo property listings for testing.
        # ============================================================
        sample_properties = [
            {
                'title': 'Modern 3-Bedroom House in Bonamoussadi',
                'description': 'Beautiful modern house with spacious rooms, fully furnished kitchen, and a large garden. Located in a quiet neighborhood with easy access to amenities.',
                'price': 45000000,
                'location': 'Bonamoussadi',
                'city': 'Douala',
                'bedrooms': 3,
                'bathrooms': 2,
                'area_sqm': 180,
                'property_type': created_types[0],  # House
                'amenities': 'Garden, Garage, Security, AC, Swimming Pool',
                'latitude': 4.0511,
                'longitude': 9.7679,
            },
            {
                'title': 'Luxury Apartment in Bastos',
                'description': 'Spacious luxury apartment in the heart of Bastos. Features modern finishes, panoramic city views, and 24/7 security.',
                'price': 35000000,
                'location': 'Bastos',
                'city': 'Yaounde',
                'bedrooms': 2,
                'bathrooms': 2,
                'area_sqm': 120,
                'property_type': created_types[1],  # Apartment
                'amenities': 'Elevator, Security, AC, Balcony, Parking',
                'latitude': 3.8480,
                'longitude': 11.4944,
            },
            {
                'title': 'Commercial Land in Kotto',
                'description': 'Prime commercial land in a rapidly developing area. Perfect for office buildings or retail centers.',
                'price': 80000000,
                'location': 'Kotto',
                'city': 'Yaounde',
                'bedrooms': 0,
                'bathrooms': 0,
                'area_sqm': 500,
                'property_type': created_types[2],  # Land
                'amenities': 'Road Access, Electricity, Water',
                'latitude': 3.8700,
                'longitude': 11.5100,
                'is_for_rent': False,
            },
            {
                'title': 'Office Space in Akwa',
                'description': 'Modern office space in the business district. Fully equipped with meeting rooms and reception area.',
                'price': 2000000,
                'location': 'Akwa',
                'city': 'Douala',
                'bedrooms': 0,
                'bathrooms': 2,
                'area_sqm': 80,
                'property_type': created_types[3],  # Office
                'amenities': 'Meeting Room, Reception, AC, Internet, Parking',
                'latitude': 4.0435,
                'longitude': 9.7043,
                'is_for_rent': True,
            },
            {
                'title': 'Beachfront Villa in Limbe',
                'description': 'Stunning beachfront villa with direct ocean access. Features a private pool, modern kitchen, and breathtaking views.',
                'price': 120000000,
                'location': 'Down Beach',
                'city': 'Limbe',
                'bedrooms': 5,
                'bathrooms': 4,
                'area_sqm': 350,
                'property_type': created_types[4],  # Villa
                'amenities': 'Pool, Beach Access, Garden, Garage, Staff Quarters, AC',
                'latitude': 4.2700,
                'longitude': 9.2100,
            },
            {
                'title': 'Furnished Studio in Bonanjo',
                'description': 'Cozy furnished studio apartment ideal for young professionals. Walking distance to shops and restaurants.',
                'price': 500000,
                'location': 'Bonanjo',
                'city': 'Douala',
                'bedrooms': 1,
                'bathrooms': 1,
                'area_sqm': 45,
                'property_type': created_types[1],  # Apartment
                'amenities': 'Furnished, AC, Internet, Security',
                'latitude': 4.0480,
                'longitude': 9.7050,
                'is_for_rent': True,
            },
        ]

        for prop_data in sample_properties:
            prop, created = Property.objects.get_or_create(
                title=prop_data['title'],
                defaults={
                    'owner': agent_user,
                    'property_type': prop_data['property_type'],
                    'description': prop_data['description'],
                    'price': prop_data['price'],
                    'location': prop_data['location'],
                    'city': prop_data['city'],
                    'country': 'Cameroon',
                    'bedrooms': prop_data['bedrooms'],
                    'bathrooms': prop_data['bathrooms'],
                    'area_sqm': prop_data['area_sqm'],
                    'amenities': prop_data['amenities'],
                    'latitude': prop_data.get('latitude'),
                    'longitude': prop_data.get('longitude'),
                    'is_for_rent': prop_data.get('is_for_rent', False),
                    'is_approved': True,
                    'status': 'available',
                }
            )
            if created:
                self.stdout.write(f"  Created property: {prop.title}")

        self.stdout.write(self.style.SUCCESS(
            "\nSample data created successfully!"
            "\n\nLogin credentials:"
            "\n  Agent: agent_demo / demo1234"
            "\n  Buyer: buyer_demo / demo1234"
            "\n  Admin: admin_demo / demo1234"
        ))
