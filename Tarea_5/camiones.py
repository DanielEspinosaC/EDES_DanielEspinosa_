class camion:
    def __init__(self, matricula, conductor, capacidad_kg, descripcion_carga, rumbo, velocidad):
        self.matricula=matricula
        self.conductor=conductor
        self.capacidad_kg=float(capacidad_kg)
        self.descripcion_carga=descripcion_carga
        self.rumbo=int(rumbo)
        self.velocidad=int(velocidad)
        self.carga=[]

    def __str__(self):
            return (f"Matricula: {self.matricula}\n"
            f"Conductor: {self.conductor}\n"
            f"Capacidad de carga: {self.capacidad_kg} kg\n"
            f"Rumbo: {self.rumbo}°\n"
            f"Descripcion de carga: {self.descripcion_carga}\n"
            f"Velocidad: {self.velocidad} km/h\n"
            f"Cajas: {len(self.carga)}\n")

    def addCaja(self,c):
        return self.carga.append(c)

    def pesoTotal(self):
        pesototal=0
        for caja in self.carga:
            pesototal+=caja.peso
        return pesototal
    
    def setVelocidad(self,n):
        self.velocidad=n
    
    def claxon(self):
        return("Piiii")
    
    def setRumbo(self,j):
        self.rumbo=j

class caja:
    def __init__(self, descripcion, peso, codigo, largo, ancho, altura):
        self.peso=float(peso)
        self.descripcion=descripcion
        self.codigo=codigo
        self.largo=float(largo)
        self.ancho=float(ancho)
        self.altura=float(altura)
 
    def __str__(self):
        return (f"Contenido de la caja: {self.descripcion}\n"
                f"Peso: {self.peso}Kg\n"
                f"Codigo: {self.codigo}\n"
                f"Largo: {self.largo}\n"
                f"Ancho: {self.ancho}\n"
                f"Altura: {self.altura}\n")

if __name__ == "__main__":

    c1=caja("zapatos",20,"daw24",24.2,43.2,20.4)
    c2=caja("zapatos",30,"kfdf",24.2,43.2,20.4)
    c3=caja("carne",15,"wivnek",100.2,20.1,30.24)
    c4=caja("carne",40,"dgjnc",12.3,52.1,84.9)
    c5=caja("carne",24,"fkfmvs",32.3,23.1,36.7)
    camion1=camion("akw234da","Manolo",400,"Textil",180,50)
    camion2=camion("daw129gg","Paco",300,"carne",20,70)
    camion1.addCaja(c1)
    camion1.addCaja(c2)
    camion1.setVelocidad(120)
    camion1.setRumbo(180)
    camion2.addCaja(c3)
    camion2.addCaja(c4)
    camion2.addCaja(c5)
    camion2.setVelocidad(90)
    camion2.setRumbo(250)
    print(camion1)
    print(f"Este es el peso total que lleva el camion: {camion.pesoTotal(camion1)} KG")
    print(camion2)
    print(f"Este es el peso total que lleva el camion: {camion.pesoTotal(camion2)} KG")
    print(camion2.claxon())