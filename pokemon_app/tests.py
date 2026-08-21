import json            

from django.core.exceptions import ValidationError
from django.urls import reverse
from django.test import Client, TestCase

from .models import Pokemon
from .test_data import all_pokemon_response, a_pokemon_response
from.serializers import PokemonSerializer

class PokemonTests(TestCase):
    def test_01_create_a_pokemon(self):
        pikachu = Pokemon(
            pokemon_type="Electric",
            name="Pikachu",
            description = "Yellow shocking fuzzball"
        )
        pikachu.full_clean()
        pikachu.save()
        
        self.assertIsInstance(pikachu, Pokemon)
        self.assertIsNotNone(pikachu.id)
        self.assertEqual(Pokemon.objects.count(),1)
        
    def test_02_create_a_pokemon_fail(self):
        pikachu = Pokemon(
            pokemon_type="electric",
            name="pikachu",
            level=0,
            description = ""
        )
        with self.assertRaises(ValidationError):
            pikachu.full_clean()


class PokemonEndPointsTests(TestCase):
       
    fixtures=[
        'move_data.json',
        'pokemon_data.json' 
    ]
    
    # runs before the PokemonEndPointsTests
    def setUp(self):
        self.client = Client()
    
    def test_01_get_all_pokemon(self):
        url = reverse('all_pokemon')
        client_response = self.client.get(url)
        resp = json.loads(client_response.content)
        self.assertEqual(resp, all_pokemon_response)
        
    def test_02_get_a_pokemon(self):
        #arg=[1] meaning the id of 1 will be passed to the url
        url=reverse('a_pokemon',args=[1])
        client_response = self.client.get(url)
        resp = json.loads(client_response.content)
        self.assertEqual(resp, a_pokemon_response)
        
    def test_03_update_a_pokemon(self):
        url = reverse('a_pokemon', args=[1])
        resp = self.client.put(
            url,
            data={
                "captured":True
            },
            content_type="application/json"                    
        )
        with self.subTest():
            self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.content)
        self.assertTrue(data["captured"])
        
    def test_04_delete_a_pokemon(self):
        url = reverse('a_pokemon', args=[3])
        resp = self.client.delete(url)
        self.assertEqual(resp.status_code, 204)
        
    def test_05_create_a_pokemon(self):
        url = reverse('all_pokemon')
        data={
                "name":"Blastoise",
                "pokemon_type":"Water",
                "captured":True
            }
        resp = self.client.post(url, data, content_type="application/json")
        data = json.loads(resp.content)
        last_insertion = PokemonSerializer(Pokemon.objects.last())
        self.assertEqual(data, last_insertion.data)