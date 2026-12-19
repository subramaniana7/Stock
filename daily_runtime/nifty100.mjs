export function addNifty100List(w,info,scope='Current list applied to all dated sheets in this workbook'){
 const s=w.worksheets.add('Nifty100 List');s.showGridLines=false;
 s.getRange('A1:D1').values=[['Symbol','Company Name','Industry','ISIN Code']];
 s.getRange('A2').write(info.members.map(r=>[r.Symbol,r['Company Name'],r.Industry,r['ISIN Code']]));
 s.getUsedRange().format.font={name:'Arial',size:11};s.getUsedRange().format.rowHeight=21;
 s.getRange('A:A').format.columnWidth=24;s.getRange('B:B').format.columnWidth=52;
 s.getRange('C:C').format.columnWidth=38;s.getRange('D:D').format.columnWidth=23;
 s.getRange('A1:D1').format={fill:'#1F4E78',font:{bold:true,color:'#FFFFFF'}};
 s.getRange('F1:G5').values=[['Index','Current Nifty 100'],['Downloaded (IST)',info.downloaded_at],['Official list',info.source],['SHA-256',info.sha256],['Membership',scope]];
 s.getRange('F:F').format.columnWidth=24;s.getRange('G:G').format.columnWidth=96;
 s.getRange('F1:G5').format.font={name:'Arial',size:11};
 s.freezePanes.freezeRows(1);s.tables.add(`A1:D${info.members.length+1}`,true,'Nifty100Constituents').showFilterButton=true;
 return s;
}
export function addNifty100Column(sheet,lastRow,memberCount){
 sheet.getRange('M1').values=[['Nifty100 TradingView Symbol']];
 sheet.getRange('M2').formulas=[[`=IF(COUNTIF('Nifty100 List'!$A$2:$A$${memberCount+1},A2)>0,A2&",","")`]];
 sheet.getRange(`M2:M${lastRow}`).fillDown();
 sheet.getRange(`M1:M${lastRow}`).format.font={name:'Arial',size:11};
 sheet.getRange('M:M').format.columnWidth=36;
 sheet.getRange('M1').format={fill:'#1F4E78',font:{bold:true,color:'#FFFFFF'},horizontalAlignment:'center'};
 sheet.tables.items[0].resize(`A1:M${lastRow}`);
}
export function verifyNifty100(sheet,lastRow,info){
 const members=new Set(info.members.map(r=>r.Symbol)),rows=sheet.getRange(`A2:M${lastRow}`).values;
 for(const row of rows)if((row[12]??'')!==(members.has(row[0])?row[0]+',':''))throw Error('Nifty100 symbol mismatch: '+row[0]);
 return rows.filter(r=>members.has(r[0])).length;
}
