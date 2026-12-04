import {describe,expect,it} from "vitest";
import {messages,options,translate} from "../../lib/locale";
import {progress} from "../../lib/api";
describe("Locale coverage",()=>{
  it("includes each message and all five options in English, Russian, and Kazakh",()=>{
    for (const values of Object.values(messages)) {
      expect(values.length).toBe(3);
      expect(values.every(value=>value.trim().length>0)).toBe(true);
    }
    expect(Object.values(options).every(options=>options.length===5)).toBe(true);
    expect(translate("kk","start")).not.toEqual(translate("en","start"));
  });
  it("represents empty, partial, and complete progress",()=>{
    expect(progress(0,0)).toBe(0);
    expect(progress(1,120)).toBe(1);
    expect(progress(119,120)).toBe(99);
    expect(progress(120,120)).toBe(100);
  });
});
