"use client";
import { useState } from "react";
import Image from "next/image";
import type { Locale } from "@/lib/locale";

import characters from "@/lib/character-registry.json";

const copy={
  en:["Profile artwork","Artwork is a personal choice","Download share card","Optional text for your card","Include displayed domain values"],
  ru:["Иллюстрация профиля","Выберите иллюстрацию по своему вкусу","Скачать открытку","Текст для открытки","Добавить значения доменов"],
  kk:["Бейін суреті","Иллюстрацияны өз қалауыңызбен таңдаңыз","Карточканы жүктеу","Карточка мәтіні","Сала мәндерін қосу"],
};
export function CharacterPanel({locale,avatar,choose,scores,lightweight}:{
  locale:Locale;avatar:string;choose:(value:string)=>void;scores:[string,number][];lightweight:boolean;
}) {
  const [text,setText]=useState("");
  const [include,setInclude]=useState(false);
  const [error,setError]=useState(false);
  const w=copy[locale];
  const artwork=characters.find(character=>character.id===avatar) ?? characters[0];
  async function share(){
    try{
      setError(false);
      const canvas=document.createElement("canvas");
      canvas.width=1080;canvas.height=640;
      const ctx=canvas.getContext("2d");
      if(!ctx) throw new Error("Canvas unavailable");
      ctx.fillStyle="#f3eefb";ctx.fillRect(0,0,1080,640);
      ctx.fillStyle="#392a61";ctx.font="600 30px system-ui";ctx.fillText("PERSONA",65,90);
      ctx.fillStyle="#211938";ctx.font="700 56px system-ui";
      ctx.fillText(artwork.name,65,172);
      const image=new window.Image();
      image.src=artwork.full_body;
      await image.decode();
      const scale=Math.min(330/image.naturalWidth,500/image.naturalHeight);
      const width=image.naturalWidth*scale, height=image.naturalHeight*scale;
      ctx.drawImage(image,855-width/2,320-height/2,width,height);
      ctx.font="400 29px system-ui";ctx.fillStyle="#544976";
      const wrapped:string[]=[];
      let line="";
      for(const word of text.replace(/\s+/g," ").split(" ")){
        if(ctx.measureText(line+" "+word).width>600 && line){wrapped.push(line);line=word;}
        else line=line?line+" "+word:word;
      }
      if(line) wrapped.push(line);
      wrapped.slice(0,4).forEach((word,i)=>ctx.fillText(word,65,238+40*i,605));
      if(include){
        scores.slice(0,5).forEach(([label,value],i)=>ctx.fillText(label+"  "+value.toFixed(1)+" / 100",65,414+i*35,605));
      }
      const blob=await new Promise<Blob|null>(resolve=>canvas.toBlob(resolve,"image/png"));
      if(!blob) throw new Error("Image export unavailable");
      const href=URL.createObjectURL(blob);
      const link=document.createElement("a");link.href=href;link.download="persona-share-card.png";link.click();
      setTimeout(()=>URL.revokeObjectURL(href),1000);
    }catch{setError(true);}
  }
  return <section className="panel report-block character-panel">
    <div className="character-portrait">
      {!lightweight && <Image src={artwork.portrait} alt="" width={108} height={108} unoptimized/>}
      <div><h2>{w[0]}</h2><p className="muted">{w[1]}</p></div>
    </div>
    <label className="check-row">{w[0]} <select value={avatar} onChange={event=>choose(event.target.value)}>
      {characters.map(character=><option key={character.id} value={character.id}>{character.name}</option>)}</select></label>
    <details><summary>{w[2]}</summary>
      <label className="share-copy">{w[3]}<textarea value={text} maxLength={160} onChange={event=>setText(event.target.value)}/></label>
      <label className="check-row"><input type="checkbox" checked={include} onChange={event=>setInclude(event.target.checked)}/>{w[4]}</label>
      <button type="button" className="button secondary" onClick={share}>{w[2]}</button>
      {error && <p role="alert">{locale==="en"?"The card could not be saved.":locale==="ru"?"Не удалось сохранить открытку.":"Карточканы сақтау мүмкін болмады."}</p>}
    </details>
  </section>;
}
