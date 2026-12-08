import os, hashlib, shutil  # hashlib untuk SHA-256, shutil untuk menghapus folder
from datetime import datetime # datetime untuk menambahkan timestamp pada dokumen
from cryptography.hazmat.primitives.ciphers.aead import AESGCM # AES-GCM untuk enkripsi simetris
from cryptography.hazmat.primitives.asymmetric import rsa, padding # RSA-PSS untuk tanda tangan digital
from cryptography.hazmat.primitives import hashes, serialization # serialization untuk menyimpan kunci RSA, 
from docx import Document # python-docx untuk membuat dokumen DOCX

ROOT=os.path.dirname(os.path.abspath(__file__)) # mendapatkan path direktori script
KEYDIR=os.path.join(ROOT,"keys") # direktori untuk menyimpan kunci
CREATED=os.path.join(ROOT,"paket_dibuat") # direktori untuk menyimpan dokumen yang dibuat
RECEIVED=os.path.join(ROOT,"paket_diterima") # direktori untuk menyimpan dokumen yang diterima

os.makedirs(KEYDIR,exist_ok=True); 
os.makedirs(CREATED,exist_ok=True); 
os.makedirs(RECEIVED,exist_ok=True)

FIELDS=[ 
    ("No. Resi","resi"), 
    ("Nama Pengirim","pengirim"),
    ("Nama Penerima","penerima"),
    ("Alamat Tujuan","alamat"),
    ("No. HP Penerima","hp"),
    ("Jenis Barang","barang"),
    ("Berat (kg)","berat"),
    ("Nilai Barang (Rp)","nilai")
]

def pause(): 
    input("\nTekan Enter untuk kembali ke menu...")
def generate_keys():
    with open(os.path.join(KEYDIR,"aes.key"),"wb") as f:f.write(AESGCM.generate_key(bit_length=256))
    private=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    
    with open(os.path.join(KEYDIR,"rsa_private.pem"),"wb") as f:f.write(private.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    with open(os.path.join(KEYDIR,"rsa_public.pem"),"wb") as f:f.write(private.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
    print("Kunci AES-256 dan RSA dibuat.")
    
def make_docx():
    values={}
    print("\n=== INPUT DATA PAKET ===")
    for label,key in FIELDS:
        values[key]=input(label+": ").strip()
        if not values[key]: print("Input kosong."); return
    doc=Document(); doc.add_heading("DOKUMEN DATA PAKET",0)
    doc.add_paragraph("Simulasi Secure Data Exchange – Gerai ke Hub")
    doc.add_paragraph("Tanggal dibuat: "+datetime.now().strftime("%d-%m-%Y %H:%M"))
    table=doc.add_table(rows=0,cols=2); table.style="Table Grid"
    for label,key in FIELDS:
        cells=table.add_row().cells; cells[0].text=label; cells[1].text=values[key]
    filename="data_paket_"+datetime.now().strftime("%Y%m%d_%H%M%S")+".docx"
    path=os.path.join(CREATED,filename); doc.save(path)
    print("[OK] DOCX dibuat di folder paket_dibuat:",filename)
    
def encrypt_package():
    if not all(os.path.isfile(os.path.join(KEYDIR,x)) for x in ["aes.key","rsa_private.pem"]):
        print("[GAGAL] Kunci belum dibuat."); return
    files=[x for x in os.listdir(CREATED) if x.lower().endswith(".docx")]
    if not files: print("[GAGAL] Tidak ada DOCX di folder paket_dibuat."); return
    print("\nDokumen tersedia:")
    for i,x in enumerate(files,1): print(f"{i}. {x}")
    try: idx=int(input("Pilih nomor dokumen: "))-1; source=os.path.join(CREATED,files[idx])
    except (ValueError,IndexError): print("Pilihan tidak valid."); return
    key=open(os.path.join(KEYDIR,"aes.key"),"rb").read()
    priv=serialization.load_pem_private_key(open(os.path.join(KEYDIR,"rsa_private.pem"),"rb").read(),password=None)
    data=open(source,"rb").read(); nonce=os.urandom(12); ciphertext=AESGCM(key).encrypt(nonce,data,None)
    digest=hashlib.sha256(ciphertext).hexdigest()
    signature=priv.sign(ciphertext,padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=padding.PSS.MAX_LENGTH),hashes.SHA256())
    docx_hash=hashlib.sha256(data).hexdigest()
    docx_sig=priv.sign(data,padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=padding.PSS.MAX_LENGTH),hashes.SHA256())
    folder=os.path.join(CREATED,"paket_"+os.path.splitext(files[idx])[0])
    if os.path.exists(folder): shutil.rmtree(folder)
    os.makedirs(folder)
    for name,content in [("dokumen_terenkripsi.bin",ciphertext),("iv.bin",nonce),("signature.bin",signature)]:
        open(os.path.join(folder,name),"wb").write(content)
    open(os.path.join(folder,"hash.txt"),"w",encoding="utf8").write(digest+"\n")
    open(os.path.join(folder,"docx_hash.txt"),"w",encoding="utf8").write(docx_hash+"\n")
    open(os.path.join(folder,"docx_signature.bin"),"wb").write(docx_sig)
    print("     Hash & tanda tangan isi DOCX asli juga disimpan. Jika DOCX diubah setelah ini, hub akan menolak.")
    print("[OK] Paket terenkripsi dibuat dalam:",os.path.relpath(folder,ROOT))
    
def receive_package():
    folders=[x for x in os.listdir(CREATED) if x.startswith("paket_") and os.path.isdir(os.path.join(CREATED,x))]
    if not folders: print("[GAGAL] Belum ada paket terenkripsi."); return
    print("\nPaket yang tersedia:")
    for i,x in enumerate(folders,1):print(f"{i}. {x}")
    try: folder=folders[int(input("Pilih nomor paket: "))-1]
    except (ValueError,IndexError): print("Pilihan tidak valid."); return
    path=os.path.join(CREATED,folder)
    try:
        cipher=open(os.path.join(path,"dokumen_terenkripsi.bin"),"rb").read()
        nonce=open(os.path.join(path,"iv.bin"),"rb").read()
        signature=open(os.path.join(path,"signature.bin"),"rb").read()
        expected=open(os.path.join(path,"hash.txt"),encoding="utf8").read().strip()
        actual=hashlib.sha256(cipher).hexdigest()
        print("1. Pemeriksaan hash SHA-256...")
        if actual!=expected: raise ValueError("Hash tidak cocok.")
        pub=serialization.load_pem_public_key(open(os.path.join(KEYDIR,"rsa_public.pem"),"rb").read())
        print("2. Verifikasi tanda tangan RSA...")
        pub.verify(signature,cipher,padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=padding.PSS.MAX_LENGTH),hashes.SHA256())
        key=open(os.path.join(KEYDIR,"aes.key"),"rb").read()
        print("3. Dekripsi AES-GCM...")
        data=AESGCM(key).decrypt(nonce,cipher,None)
        print("4. Pemeriksaan DOCX kiriman terhadap tanda tangan Gerai...")
        base=folder[:-len("_DIUBAH")] if folder.endswith("_DIUBAH") else folder
        src=os.path.join(CREATED,base[len("paket_"):]+".docx")
        hp=os.path.join(path,"docx_hash.txt"); sp=os.path.join(path,"docx_signature.bin")
        if os.path.isfile(hp) and os.path.isfile(sp):
            if not os.path.isfile(src): raise ValueError("DOCX kiriman tidak ditemukan.")
            sent=open(src,"rb").read()
            if hashlib.sha256(sent).hexdigest()!=open(hp,encoding="utf8").read().strip():
                raise ValueError("Isi DOCX kiriman berbeda dari yang ditandatangani (DOCX telah diubah).")
            pub.verify(open(sp,"rb").read(),sent,padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=padding.PSS.MAX_LENGTH),hashes.SHA256())
            print("   [OK] DOCX kiriman sama dengan yang ditandatangani.")
        else:
            print("   (paket lama tanpa tanda tangan DOCX, dilewati - buat ulang lewat menu 3)")
        name=folder.replace("paket_","")+"_diterima.docx"
        dest=os.path.join(RECEIVED,name)
        open(dest,"wb").write(data)
        print("[OK] Paket lolos verifikasi dan didekripsi.")
        print("Dokumen hasil disimpan di folder paket_diterima:",name)
    except Exception as e: print("[DITOLAK] Verifikasi/dekripsi gagal:",e)
    

def tamper_package():
    """Simulasi: DOCX diubah (mis. di Word), lalu dimasukkan ke paket yang sudah ditandatangani."""
    folders=[x for x in os.listdir(CREATED) if x.startswith("paket_") and os.path.isdir(os.path.join(CREATED,x)) and not x.endswith("_DIUBAH")]
    if not folders: print("[GAGAL] Belum ada paket terenkripsi. Jalankan menu 3 dulu."); return
    print("\nPaket asli yang tersedia:")
    for i,x in enumerate(folders,1):print(f"{i}. {x}")
    try: folder=folders[int(input("Pilih nomor paket: "))-1]
    except (ValueError,IndexError): print("Pilihan tidak valid."); return
    edited=input("Path DOCX hasil editan (salin DOCX asli, ubah isinya di Word, simpan): ").strip().strip('"')
    if not os.path.isfile(edited): print("[GAGAL] File tidak ditemukan."); return
    src=os.path.join(CREATED,folder); dst=src+"_DIUBAH"
    if os.path.exists(dst): shutil.rmtree(dst)
    shutil.copytree(src,dst)  # salinan paket; hash.txt dan signature.bin tetap yang LAMA
    key=open(os.path.join(KEYDIR,"aes.key"),"rb").read()
    nonce=os.urandom(12); cipher=AESGCM(key).encrypt(nonce,open(edited,"rb").read(),None)
    open(os.path.join(dst,"dokumen_terenkripsi.bin"),"wb").write(cipher)
    open(os.path.join(dst,"iv.bin"),"wb").write(nonce)
    print("[OK] Paket dimanipulasi dibuat:",os.path.basename(dst))
    print("     Isi dokumen diganti, tetapi hash & tanda tangan masih milik dokumen asli.")
    print("     Sekarang pilih menu 4 dan pilih paket berakhiran _DIUBAH.")

def describe():
    print("""
        SIMULASI GERAI -> HUB
        Gerai membuat DOCX data paket, menyimpan dokumen asli dalam paket_dibuat,
        lalu enkripsi AES-GCM. Hash SHA-256 dan tanda tangan RSA-PSS dibuat atas ciphertext.
        Hub memeriksa hash dan tanda tangan, lalu mendekripsi dokumen.
        Dokumen yang diterima disimpan di paket_diterima.
        Simulasi lokal satu komputer; bukan pertukaran jaringan nyata.
    """)
    
def main():
    while True:
        print("\n"+"="*43+"\n      SECURE DATA EXCHANGE\n         GERAI - HUB\n"+"="*43)
        print("1. Buat Kunci\n2. Buat DOCX\n3. Enkripsi (Gerai)\n4. Deskripsi dan Verifikasi (Hub)\n5. Simulasi Serangan (ubah DOCX di dalam paket)\n6. Keluar")
        choice=input("\nPilih menu [1-6]: ").strip()
        if choice=="1": generate_keys()
        elif choice=="2": make_docx()
        elif choice=="3": encrypt_package()
        elif choice=="4": receive_package()
        elif choice=="5": tamper_package()
        elif choice=="6": print("Program selesai."); break
        else: print("Menu tidak tersedia.")
        pause()
if __name__=="__main__": main()
