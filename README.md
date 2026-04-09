# 💍 Presupuesto de Boda — Guía Railway

Resultado final: link como https://boda-presupuesto-production.up.railway.app
Datos guardados permanentemente. Funciona en celular y computadora.

## PASO 1 — GitHub
1. Ve a github.com → Sign up → confirma correo
2. Clic "New" → nombre: boda-presupuesto → Public → Create
3. Clic "uploading an existing file"
4. Arrastra TODOS los archivos del ZIP aquí
5. Clic "Commit changes"

## PASO 2 — Railway
1. Ve a railway.app → "Login with GitHub"
2. "+ New Project" → "Provision PostgreSQL" → espera 30 seg
3. Clic en el bloque PostgreSQL → pestaña "Variables" → copia DATABASE_URL
4. "+ New" → "GitHub Repo" → selecciona "boda-presupuesto"
5. Clic en tu app → "Variables" → "+ New Variable"
   Key: DATABASE_URL / Value: (lo que copiaste)
6. Pestaña "Settings" → "Generate Domain" → ¡ya tienes tu link!

## Costo
Railway gratis: $5 USD crédito/mes. Esta app gasta ~$0.50/mes. Es gratis en la práctica.

Desarrollado por Geovany Guardado
