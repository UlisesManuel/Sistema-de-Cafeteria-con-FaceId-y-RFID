Paso 1 crear el .env    
cp .env.example .env
Paso 2 levantar el contenedor   
docker compose up -d
Paso 3 verificar
docker ps
Paso 4 ver historial
docker logs cafeteria-postgres