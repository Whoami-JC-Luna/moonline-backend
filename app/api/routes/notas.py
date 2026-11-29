from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import SesionBD, UsuarioActual
from app.api.documentacion import errores
from app.api.permisos import asistente_del_usuario, nota_del_usuario
from app.models import Nota
from app.schemas import Mensaje, NotaCreate, NotaOut, NotaUpdate

router = APIRouter(prefix="/notas", tags=["Notas"], responses=errores(401, 422))


@router.post("", response_model=NotaOut, summary="Crear una nota", responses=errores(404))
def crear_nota(nota: NotaCreate, db: SesionBD, usuario: UsuarioActual):
    if nota.id_asistente is not None:
        asistente_del_usuario(db, nota.id_asistente, usuario)

    nueva = Nota(contenido=nota.contenido, id_asistente=nota.id_asistente, id_usuario=usuario.id_usuario)
    db.add(nueva)
    db.commit()
    db.refresh(nueva)
    return nueva


@router.get("", response_model=list[NotaOut], summary="Listar mis notas")
def listar_notas(db: SesionBD, usuario: UsuarioActual):
    return db.scalars(select(Nota).where(Nota.id_usuario == usuario.id_usuario)).all()


@router.get(
    "/asistente/{id_asistente}",
    response_model=list[NotaOut],
    summary="Listar las notas de un asistente",
    responses=errores(404),
)
def obtener_notas_por_asistente(id_asistente: int, db: SesionBD, usuario: UsuarioActual):
    asistente_del_usuario(db, id_asistente, usuario)
    return db.scalars(select(Nota).where(Nota.id_asistente == id_asistente)).all()


@router.patch("/{id_nota}", response_model=NotaOut, summary="Editar una nota", responses=errores(404))
def actualizar_nota(id_nota: int, cambios: NotaUpdate, db: SesionBD, usuario: UsuarioActual):
    nota = nota_del_usuario(db, id_nota, usuario)
    nota.contenido = cambios.contenido
    db.commit()
    db.refresh(nota)
    return nota


@router.delete("/{id_nota}", response_model=Mensaje, summary="Eliminar una nota", responses=errores(404))
def eliminar_nota(id_nota: int, db: SesionBD, usuario: UsuarioActual):
    db.delete(nota_del_usuario(db, id_nota, usuario))
    db.commit()
    return {"mensaje": "Nota eliminada correctamente"}
