from .serializers import PokemonSerializer
from .models import Pokemon
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status as s
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticatedOrReadOnly
# Class Views

class AllPokemon(APIView):
    #axios.get => def get()
    #axios.post => def post()
    #axios.put => def put()
    #axios.delete => def delete()
    
    permission_classes =[IsAuthenticatedOrReadOnly]
    
    def get(self, request):
        # Goal is to return all Pokemon from DB
        # Step 1: get all the pokemon from the DB
        pokemon = Pokemon.objects.all().order_by("id")
        # Step 2: serialize the pokemon
        ser_poke = PokemonSerializer(pokemon, many=True)
        # Step 3: send back a response
        return Response(ser_poke.data)
    
    def post(self, request):
        new_pokemon = PokemonSerializer(data=request.data)
        if new_pokemon.is_valid():
            new_pokemon.save()
            return Response(new_pokemon.data, status=s.HTTP_201_CREATED)
        else:
            return Response(new_pokemon.errors, status=s.HTTP_400_BAD_REQUEST)
    
class APokemon(APIView):
    
    permission_classes =[IsAuthenticatedOrReadOnly]
    
    #not an endpoint, helper function
    def retrieve_pokemon(self, id):
        if isinstance(id, int):
            pokemon=get_object_or_404(Pokemon, id=id)
        else:
            pokemon=get_object_or_404(Pokemon, name__iexact=id)
        return pokemon
    
    #not logged in
    def get(self, request, id):
        # look up the pokemon by id
        # SELECT * FROM pokemon WHERE id=id
        pokemon = self.retrieve_pokemon(id)
        ser_pokemon=PokemonSerializer(pokemon)
        return Response(ser_pokemon.data)
    
    #logged in
    def put(self, request, id):
        pokemon = self.retrieve_pokemon(id)
        ser_pokemon = PokemonSerializer(pokemon, data=request.data, partial=True)
        if ser_pokemon.is_valid():
            ser_pokemon.save()
            return Response(ser_pokemon.data, status=s.HTTP_200_OK)
        else:
            return Response(ser_pokemon.errors, status=s.HTTP_400_BAD_REQUEST)
    
    #logged in    
    def delete(self, request, id):
        pokemon = self.retrieve_pokemon(id)
        pokemon.delete()
        return Response(None, status=s.HTTP_204_NO_CONTENT)
    

    