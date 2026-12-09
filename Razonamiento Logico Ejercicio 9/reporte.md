# Reporte Encadenamiento en la biblioteca

### ¿Por qué Becario(Ana) aparece en el encadenamiento hacia adelante de AccesoNoche(Ana) y no en el de hacia atrás?
Basicamente porque el encadenamiento hacia adelante se ve como un algoritmo dirigido por los datos, siendo que en cada ronda aplica las reglas aplicables sobre los hechos ya conocidos hasta poder alcanzar un punto fijo, sin la necesidad de detenerse, como las variables Estudiante(Ana) y TieneCredencial(Ana) son reales y verdaderas desde un inicio, entonces la regla R_beca se va a disparar hacia la primera ronda y generara Becario(Ana), mientras que en el caso de hacia atrás es dirigido por la meta principalmente, es decir que parte exclusivamente de AccesoNoche(Ana) y solo va a explorar las reglas cuya cabeza logre poder relacionarlas con la meta o sus submetas segun sea el caso al ser que Becario(x) nunca aparece como una premisa o variable para poder probar entonces AccesoNoche(Ana), R_beca jamás se evaluaara y por tanto no se mostrara en el encadenamiento hacia atras

### ¿Por qué hacia atrás prueba R_miembro_est al buscar Miembro(Marta), si Marta es profesora?
Esto sucede ya que el motor de inferencia funciona de tal manera que puramente no conoce previamente el rol semantico de la persona, Marta, en este caso en concreto, al intentar buscar comprobar la submeta siendo Miembro(Marta), entonces recorre las reglas de la base de conocimiento en el orden estricto en el que estas fueron declaradas, como R_miembro_est precede a R_miembro_prof y su principal Miembro(x) unifica con Miembro(Marta) mediante {x: Marta}, el algoritmo trata de probar primero Estudiante(Marta), al haber comprobado que no existe ese hecho ni tiene algun tipo de regla que lo deduzca, entonces retrocede (backtracking) y pasara a la siguiente regla, logrando probar la meta con Profesor(Marta).

### Resultado al añadir TieneCredencial(Luis) y consultar AccesoNoche(Luis)
Al momento de incorporar el hecho llamado "TieneCredencial(Luis)" a la base de conocimiento principal y posteriormente ejecutar el programa completamente, la consulta AccesoNoche(Luis) quedara probada en los dos algoritmos, en el encadenamiento hacia adelante se derivan 8 nuevos en total de la siguiente forma:
Miembro(Ana)
Miembro(Luis) (new)
Miembro(Marta)
Becario(Ana)
Becario(Luis) (new)
AccesoNoche(Ana)
AccesoNoche(Marta)
AccesoNoche(Luis) (new)
En el encadenamiento hacia atrás, AccesoNoche(Luis) se prueba directamente mediante R_acceso y R_miembro_est usando Estudiante(Luis), TieneCredencial(Luis) y HorarioNocturno(Hoy).