import { l, date } from './i18n.js';
import { icon } from './icons.js';
import { openSidePanel } from './side-panel.js';

// Local access management only. A grant never changes a vendor account's rights
// or commissions control on equipment. There are no automatic mutations here.
export async function openPlantSharing(ui, site) {
  const { e, div, p, btn, select, input, field, api } = ui;
  const context = () => JSON.stringify([ui.state.epoch, ui.state.site, ui.state.me?.user?.id, location.hash]);
  const owner = context();
  const body = div('plant-sharing-body');
  const status = p(l('Đang tải chia sẻ…','Loading access…'),'small muted');
  status.setAttribute('role','status');
  const rows = div('plant-sharing-list');
  const editor = div('plant-sharing-editor'); editor.hidden = true;
  const panel = openSidePanel(ui,l('Chia sẻ nhà máy','Share plant'),
    div('sharing-plant-heading',icon('plant'),div('stack',e('strong',site.name || l('Nhà máy','Plant')),
      p(site.address || site.display_metadata?.address || '','small muted'))),body);
  panel.classList.add('plant-sharing-panel');
  const current = () => panel.isConnected && panel.open && owner === context();
  const invalid = () => { if (owner !== context()) panel.close(); };
  const observer=new MutationObserver(invalid);observer.observe(document.body,{childList:true,subtree:true});
  window.addEventListener('hashchange',invalid);
  panel.addEventListener('close',()=>{observer.disconnect();window.removeEventListener('hashchange',invalid);},{once:true});
  const scope = '/sites/'+encodeURIComponent(site.id)+'/shares';
  let loaded, busy = false;
  const add = btn(l('Thêm chia sẻ','Add sharing'),()=>{
    editor.hidden=false; rows.hidden=true; add.hidden=true; drawEditor();
  },'primary');
  add.prepend(icon('plus'));
  body.append(status,rows,editor,div('sharing-footer',
    p(l('Quyền truy cập trong SolarOne','Access within SolarOne'),'small muted'),add));
  const fail = () => { status.textContent=l('Chưa tải được chia sẻ. Thử lại sau.','Could not load sharing. Try again later.'); };
  const load = async () => {
    try {
      const result = await api(scope);
      if (!current()) return;
      if (result.site_id !== site.id || !Array.isArray(result.grants)) throw new Error('invalid_shares');
      loaded=result; status.textContent=''; drawRows();
      add.disabled=false;
    } catch { if(current()){fail();add.disabled=true;} }
  };
  const label = type => type==='organization'?l('Tổ chức','Organization'):l('Người dùng','User');
  const drawRows = () => {
    rows.replaceChildren();
    const grants = loaded.grants.filter(g=>!g.revoked_at);
    if (!grants.length) rows.append(div('sharing-empty',icon('user'),e('strong',l('Chưa có chia sẻ','No sharing yet')),
      p(l('Chia sẻ nhà máy với người dùng hoặc tổ chức.','Share this plant with a user or organization.'),'muted')));
    for (const grant of grants) {
      const expired = grant.expires_at && Date.parse(grant.expires_at)<=Date.now();
      const name = (grant.recipient_type==='organization'?loaded.recipients?.organizations:loaded.recipients?.users)
        ?.find(r=>r.id===grant.recipient_id)?.name || grant.recipient_id;
      const row = div('sharing-access-row',div('sharing-recipient-icon',icon(grant.recipient_type==='organization'?'plant':'user')),
        div('sharing-recipient',e('strong',name),e('span',label(grant.recipient_type),'small muted')),
        div('sharing-permission',e('strong',grant.permission==='CONTROL'?l('Giám sát + điều khiển','Monitor + control'):l('Chỉ giám sát','Monitor only')),
          e('span',expired?l('Đã hết hạn','Expired'):grant.expires_at?date(grant.expires_at):l('Không giới hạn thời gian','No time limit'),'small muted')));
      const revoke = btn('',()=>{
        confirmation.hidden=false; revoke.hidden=true;
      },'icon-button'); revoke.append(icon('trash'));
      revoke.setAttribute('aria-label',l('Thu hồi chia sẻ với ','Revoke access for ')+name);
      const confirmation = div('sharing-revoke-confirm',p(l('Thu hồi quyền truy cập?','Revoke this access?')),
        btn(l('Hủy','Cancel'),()=>{confirmation.hidden=true;revoke.hidden=false;}),
        btn(l('Thu hồi','Revoke'),async()=>{
          if(busy || !current())return;
          busy=true;
          try {await api(scope+'/'+encodeURIComponent(grant.id),undefined,'DELETE');if(current())await load();}
          catch {if(current())status.textContent=l('Chưa thu hồi được chia sẻ. Thử lại sau.','Could not revoke sharing. Try again later.');}
          finally {busy=false;}
        },'secondary'));
      confirmation.hidden=true; row.append(revoke,confirmation); rows.append(row);
    }
  };
  const drawEditor = () => {
    const type = select([['user',l('Người dùng','User')],['organization',l('Tổ chức','Organization')]],'user');
    const recipient = select([], '');
    const populate = () => { recipient.replaceChildren();
      const choices = type.value==='organization'?loaded.recipients?.organizations:loaded.recipients?.users;
      const placeholder=e('option',l('Chọn người nhận','Select recipient'));placeholder.value='';recipient.append(placeholder);
      for(const row of choices || []){const option=e('option',row.name || row.id);option.value=row.id;recipient.append(option);}
    };
    type.onchange=populate; populate();
    const permission=select([['VIEW',l('Chỉ giám sát','Monitor only')],['CONTROL',l('Giám sát + điều khiển','Monitor + control')]],'VIEW');
    const duration=select([['unlimited',l('Không giới hạn thời gian','No time limit')],['until',l('Đến ngày…','Until a date…')]],'unlimited');
    const expires=input('datetime-local'); expires.required=true;
    const expiryField=field(l('Ngày hết hạn','Expires on'),expires); expiryField.hidden=true;
    duration.onchange=()=>{expiryField.hidden=duration.value!=='until';};
    const save=btn(l('Lưu chia sẻ','Save sharing'),async()=>{
      if(busy || !current())return;
      if(!recipient.value){recipient.focus();return;}
      let expiry=null;
      if(duration.value==='until'){
        const value=new Date(expires.value);
        if(!Number.isFinite(value.getTime()) || value<=new Date()){expires.reportValidity();expires.focus();return;}
        expiry=value.toISOString();
      }
      busy=true;save.disabled=true;status.textContent=l('Đang lưu…','Saving…');
      try {
        await api(scope,{recipient_type:type.value,recipient_id:recipient.value,permission:permission.value,expires_at:expiry});
        if(!current())return;
        editor.hidden=true;rows.hidden=false;add.hidden=false;await load();
      } catch {if(current())status.textContent=l('Chưa lưu được chia sẻ. Kiểm tra người nhận và thời hạn.','Could not save sharing. Check the recipient and expiry.');}
      finally {busy=false;save.disabled=false;}
    },'primary');
    editor.replaceChildren(e('h3',l('Thêm chia sẻ','Add sharing')),div('sharing-form-grid',
      field(l('Chia sẻ với','Share with'),type),field(l('Người nhận','Recipient'),recipient),field(l('Quyền','Permission'),permission),field(l('Thời hạn','Duration'),duration),expiryField),
      p(l('Quyền điều khiển vẫn phụ thuộc vai trò và khả năng của thiết bị.','Control remains subject to the recipient’s role and equipment capabilities.'),'small muted'),
      div('form-actions',btn(l('Hủy','Cancel'),()=>{editor.hidden=true;rows.hidden=false;add.hidden=false;}),save));
    type.focus();
  };
  add.disabled=true; await load(); return panel;
}

export async function openSharingOrganizations(ui) {
  const {e,div,p,btn,api,input,field,select}=ui;
  const body=div('sharing-organizations');
  const status=p(l('Đang tải…','Loading…'),'small muted');status.setAttribute('role','status');
  const panel=openSidePanel(ui,l('Tổ chức nhận chia sẻ','Sharing organizations'),status,body);
  panel.classList.add('plant-sharing-panel');
  const owner=JSON.stringify([ui.state.epoch,ui.state.site,ui.state.me?.user?.id,location.hash]);
  const current=()=>panel.isConnected && panel.open && owner===JSON.stringify([ui.state.epoch,ui.state.site,ui.state.me?.user?.id,location.hash]);
  const changed=()=>{if(panel.open && !current())panel.close();};
  const observer=new MutationObserver(changed);observer.observe(document.body,{childList:true,subtree:true});
  window.addEventListener('hashchange',changed);
  panel.addEventListener('close',()=>{observer.disconnect();window.removeEventListener('hashchange',changed);},{once:true});
  let busy=false;
  const load=async()=>{
    try{
      const result=await api('/access/organizations');if(!current())return;
      body.replaceChildren();status.textContent='';
      for(const org of result.organizations){
        const members=div('sharing-member-list');
        for(const id of org.member_ids || []){
          const remove=btn(l('Bỏ khỏi tổ chức','Remove member'),async()=>{
            if(busy || !current())return;busy=true;
            try{await api('/access/organizations/'+encodeURIComponent(org.id)+'/members/'+encodeURIComponent(id),undefined,'DELETE');if(current())await load();}
            catch{if(current())status.textContent=l('Chưa cập nhật được thành viên.','Could not update the member.');}finally{busy=false;}
          },'secondary');
          members.append(div('sharing-member',e('span',id),remove));
        }
        const member=select([['',l('Chọn người dùng','Select a user')],...result.users.filter(u=>!(org.member_ids || []).includes(u.id)).map(u=>[u.id,u.id])]);
        const add=btn(l('Thêm thành viên','Add member'),async()=>{
          if(busy || !current() || !member.value)return;busy=true;
          try{await api('/access/organizations/'+encodeURIComponent(org.id)+'/members',{user_id:member.value});if(current())await load();}
          catch{if(current())status.textContent=l('Chưa thêm được thành viên.','Could not add the member.');}finally{busy=false;}
        });
        const group=e('details','','sharing-organization');group.append(e('summary',org.name+' · '+(org.member_ids || []).length),members,
          field(l('Người dùng','User'),member),add);body.append(group);
      }
      const name=input('text');name.maxLength=120;
      const create=btn(l('Tạo tổ chức','Create organization'),async()=>{
        if(busy || !current() || !name.value.trim())return;busy=true;
        try{await api('/access/organizations',{name:name.value.trim()});if(current())await load();}
        catch{if(current())status.textContent=l('Chưa tạo được tổ chức.','Could not create the organization.');}finally{busy=false;}
      },'primary');
      body.append(div('sharing-organization-create',e('h3',l('Tổ chức mới','New organization')),field(l('Tên tổ chức','Organization name'),name),create));
    }catch{if(current()){body.replaceChildren();status.textContent=l('Chưa tải được tổ chức. Thử lại sau.','Could not load organizations. Try again later.');}}
  };
  await load();return panel;
}
