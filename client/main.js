import axios from 'axios';

const getAllPokemon = async()=>{
    let response = await axios.get(
        "http://localhost:8000/api/v1/pokemon"
    )
    console.log(response.data)
}
getAllPokemon()

const getAPokemon = async(idParam)=>{
    let response = await axios.get(
        `http://localhost:8000/api/v1/pokemon/${idParam}/`
    )
    console.log(response.data)
}

const updatePokemon = async (idParam)=>{
    let response = await axios.put(
        `http://localhost:8000/api/v1/pokemon/${idParam}/`,
        {
            "captured": true,
            "description": "This is a yellow furry lightening bolt mouse"
        }

    )
    console.log(response.data)
    console.log(response.status)
}

updatePokemon(1)

const createPokemon = async()=>{
    let response = await axios.post(
        `http://localhost:8000/api/v1/pokemon/`,
        data
    )
    console.log(response.data)
    console.log(response.status)
}    
let data=   {
            "name":"Blastoise",
            "pokemon_type": "Water",
            "captured": true
        }
// createPokemon(1,data)
    
const deletePokemon = async(idParam)=>{
    let response = await axios.delete(
        `http://localhost:8000/api/v1/pokemon/${idParam}/`
    )
    console.log(response.data)
    console.log(response.status)
}
deletePokemon(13)