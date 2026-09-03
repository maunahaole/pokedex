import axios from 'axios';

// AUTH


const loginUser = async()=>{
    let response = await axios.post(
        "http://localhost:8000/api/v1/trainers/login/",
        {
            "email":"dom@yahoo.com",
            "password": "12345"
        }
        
    )
    console.log(response.data)
}
//loginUser()


const registerUser = async()=>{
    try{
        let response = await axios.post(
            "http://localhost:8000/api/v1/trainers/register/",
            {
                "email":"ash@pallet.town",
                "password": "12345"
            }
        )
        console.log(response.data)
        console.log(response.status)
    } catch(error){
        console.log(error.response.status, error.response.data)
    }
}
//registerUser()


const logOutUser = async () =>{
    const response = await axios.post(
        "http://localhost:8000/api/v1/trainers/logout/",
        null,
        {
            headers:{
                Authorization: "Token d28ee22dba696163b9208d48380f5360d6da1fb7"
            }
        }
    )
    console.log(response.data)
    console.log(response.status)
}
//logOutUser()


const getInfo = async () =>{
    const response = await axios.get(
        "http://localhost:8000/api/v1/trainers",
        {
            headers:{
                Authorization: "Token e691cce83d431f9a2f538bcb99c1f15bd18c2309"
            }
        }
    )
    console.log(response.data)
    console.log(response.status)
}
//getInfo()

// CRUD

const getAllPokemon = async()=>{
    let response = await axios.get(
        "http://localhost:8000/api/v1/pokemon"
    )
    console.log(response.data)
}
//getAllPokemon()


const getAPokemon = async(idParam)=>{
    let response = await axios.get(
        `http://localhost:8000/api/v1/pokemon/${idParam}/`
    )
    console.log(response.data)
}
//getAPokemon(1)


const updatePokemon = async (idParam)=>{
    let response = await axios.put(
        `http://localhost:8000/api/v1/pokemon/${idParam}/`,
        {
            "captured": true,
            "description": "This is a yellow furry lightening bolt mouse"
        },
        {
            headers:{
                Authorization: "Token e691cce83d431f9a2f538bcb99c1f15bd18c2309"
            }
        }
    )
    console.log(response.data)
    console.log(response.status)
}
//updatePokemon(1)
let headers = {
                headers:{
                    Authorization: "Token e691cce83d431f9a2f538bcb99c1f15bd18c2309"
                }
            }

const createPokemon = async()=>{
    let response = await axios.post(
        `http://localhost:8000/api/v1/pokemon/`,
        data,
        headers
    )
    console.log(response.data)
    console.log(response.status)
}    
let data=   {
            "name":"Blastoise",
            "pokemon_type": "Water",
            "captured": true
        }
//createPokemon(data)


const deletePokemon = async(idParam)=>{
    let response = await axios.delete(
        `http://localhost:8000/api/v1/pokemon/${idParam}/`,
        headers
    )
    console.log(response.data)
    console.log(response.status)
}
deletePokemon(12)

