import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8011";

const FOOD_IMAGES = {
  southIndian: [
    "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?auto=format&fit=crop&w=900&q=82",
    "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?auto=format&fit=crop&w=900&q=82",
  ],
  biryani: ["https://images.unsplash.com/photo-1633945274405-b6c8069047b0?auto=format&fit=crop&w=900&q=82"],
  chinese: ["https://images.unsplash.com/photo-1569718212165-3a8278d5f624?auto=format&fit=crop&w=900&q=82"],
  street: ["https://images.unsplash.com/photo-1601050690597-df0568f70950?auto=format&fit=crop&w=900&q=82"],
  desserts: ["https://images.unsplash.com/photo-1578985545062-69928b1d9587?auto=format&fit=crop&w=900&q=82"],
  healthy: ["https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=900&q=82"],
  northIndian: ["https://images.unsplash.com/photo-1567188040759-fb8a883dc6d8?auto=format&fit=crop&w=900&q=82"],
  pizza: ["https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?auto=format&fit=crop&w=900&q=82"],
  general: ["https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=900&q=82"],
};

function categoryImage(category, seed = "") {
  const images = FOOD_IMAGES[category] || FOOD_IMAGES.general;
  let hash = 0;
  for (const char of seed) hash = ((hash * 31) + char.charCodeAt(0)) >>> 0;
  return images[hash % images.length];
}

function imageFallback(event) {
  event.currentTarget.onerror = null;
  event.currentTarget.style.display = "none";
  event.currentTarget.parentElement?.classList.add("image-fallback");
}

function dishImage(name = "") {
  const value = name.toLowerCase();
  if (value.includes("dosa") || value.includes("idli") || value.includes("uttapam")) return categoryImage("southIndian", name);
  if (value.includes("biryani")) return categoryImage("biryani", name);
  if (/noodle|chow mein|fried rice|manchurian/.test(value)) return categoryImage("chinese", name);
  if (/chaat|pani puri|samosa|vada pav/.test(value)) return categoryImage("street", name);
  if (/cake|sweet|dessert|ice cream|gulab|jalebi|brownie/.test(value)) return categoryImage("desserts", name);
  if (/salad|healthy|bowl|quinoa|smoothie/.test(value)) return categoryImage("healthy", name);
  if (/pizza/.test(value)) return categoryImage("pizza", name);
  if (/paneer|thali|tikka|curry|masala|naan|dal/.test(value)) return categoryImage("northIndian", name);
  return categoryImage("general", name);
}

function restaurantImage(restaurant = {}) {
  const value = `${restaurant.name || ""} ${restaurant.cuisine || ""}`.toLowerCase();
  const seed = `${restaurant.id || ""}-${restaurant.name || ""}`;
  if (value.includes("dosa") || value.includes("south indian") || value.includes("idli")) return categoryImage("southIndian", seed);
  if (value.includes("biryani")) return categoryImage("biryani", seed);
  if (value.includes("chinese") || value.includes("noodle") || value.includes("fried rice")) return categoryImage("chinese", seed);
  if (value.includes("street") || value.includes("chaat")) return categoryImage("street", seed);
  if (value.includes("dessert") || value.includes("sweet") || value.includes("cake")) return categoryImage("desserts", seed);
  if (value.includes("healthy") || value.includes("salad")) return categoryImage("healthy", seed);
  if (value.includes("pizza")) return categoryImage("pizza", seed);
  if (value.includes("north indian") || /indian|tikka|curry|paneer|thali/.test(value)) return categoryImage("northIndian", seed);
  return categoryImage("general", seed);
}

function App() {
  const [token, setToken] = useState(localStorage.getItem("twiggy_token") || "");
  const [mode, setMode] = useState("signup");
  const [loginToken, setLoginToken] = useState("");
  const [profile, setProfile] = useState({diet:"veg", allergens:"", city:"Bengaluru", budget:500, delivery_address:"", delivery_lat:"", delivery_lng:""});
  const [restaurants, setRestaurants] = useState([]);
  const [menu, setMenu] = useState([]);
  const [selectedRestaurant, setSelectedRestaurant] = useState(null);
  const [restaurantQuery, setRestaurantQuery] = useState("");
  const [cart, setCart] = useState({items:[],total_price:0});
  const [preview, setPreview] = useState(null);
  const [orders, setOrders] = useState([]);
  const [messages, setMessages] = useState([]);
  const [chat, setChat] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const chatBottom = useRef(null);

  async function api(path, options={}) {
    const headers = {"Content-Type":"application/json", ...(token ? {Authorization:`Bearer ${token}`} : {})};
    const res = await fetch(API+path,{...options,headers:{...headers,...(options.headers||{})}});
    const data = await res.json().catch(()=>({detail:res.statusText}));
    if(!res.ok) throw new Error(data.detail || "Request failed");
    return data;
  }

  async function signup() {
    setLoading(true); setError("");
    try {
      const data=await api("/api/eval/token",{method:"POST",headers:{},body:JSON.stringify({
        diet:profile.diet,
        allergens:profile.allergens ? profile.allergens.split(",").map(x=>x.trim()).filter(Boolean):[],
        city:profile.city,
        budget:Number(profile.budget),
        delivery_address:profile.delivery_address || null,
        delivery_lat:profile.delivery_lat === "" ? null : Number(profile.delivery_lat),
        delivery_lng:profile.delivery_lng === "" ? null : Number(profile.delivery_lng),
      })});
      localStorage.setItem("twiggy_token",data.token); setToken(data.token);
    } catch(e){setError(e.message)} finally {setLoading(false)}
  }

  async function login() {
    setLoading(true); setError("");
    try {
      await api("/api/login",{method:"POST",headers:{},body:JSON.stringify({token:loginToken})});
      localStorage.setItem("twiggy_token",loginToken); setToken(loginToken);
    } catch(e){setError(e.message)} finally {setLoading(false)}
  }

  async function refresh() {
    if(!token)return;
    try {
      const p=await api("/api/profile"); setProfile({...p,allergens:(p.allergens||[]).join(",")});
      const vegOnly=p.diet==="veg" || p.diet==="jain";
      const city=encodeURIComponent(p.city||"");
      setRestaurants((await api(`/api/restaurants?city=${city}&min_rating=0&veg_only=${vegOnly}&open_only=true`)).restaurants||[]);
      setCart(await api("/api/cart"));
      setOrders((await api("/api/orders")).orders||[]);
    } catch(e){setError(e.message)}
  }

  useEffect(()=>{refresh()},[token]);
  useEffect(()=>{chatBottom.current?.scrollIntoView({behavior:"smooth"})},[messages]);

  async function openMenu(restaurant){
    setError("");
    try{
      const result=await api(`/api/restaurants/${restaurant.id}/menu`);
      setSelectedRestaurant(restaurant);
      setMenu(result.menu||[]);
    }catch(e){setError(e.message)}
  }
  async function addDish(d){try{await api("/api/cart/items",{method:"POST",body:JSON.stringify({dish_id:d.id,quantity:1})});setCart(await api("/api/cart"))}catch(e){setError(e.message)}}
  async function setQty(id,q){try{await api(`/api/cart/items/${id}`,{method:"PUT",body:JSON.stringify({quantity:Number(q)})});setCart(await api("/api/cart"))}catch(e){setError(e.message)}}
  async function remove(id){try{await api(`/api/cart/items/${id}`,{method:"DELETE"});setCart(await api("/api/cart"))}catch(e){setError(e.message)}}

  async function createPreview(){
    setError("");
    try{setPreview(await api("/api/orders/preview",{method:"POST"}))}catch(e){setError(e.message)}
  }
  async function place(){
    if(!preview)return;
    try{
      const result=await api(`/api/orders/place?confirmation_id=${encodeURIComponent(preview.confirmation_id)}`,{method:"POST"});
      setPreview(null);await refresh();setMessages(m=>[...m,{role:"assistant",content:`Order ${result.order_id} placed successfully. Status: ${result.status}.`}]);
    }catch(e){setError(e.message)}
  }

  async function sendChat(e){
    e.preventDefault(); if(!chat.trim())return;
    const text=chat;setChat("");setLoading(true);setError("");
    setMessages(m=>[...m,{role:"user",content:text},{role:"assistant",content:"",toolCalls:[]}]);
    try{
      const res=await fetch(API+"/api/chat/stream",{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({message:text})});
      if(!res.ok)throw new Error((await res.json()).detail||"Chat request failed");
      const reader=res.body.getReader(),decoder=new TextDecoder();let buffer="";
      while(true){
        const {done,value}=await reader.read();if(done)break;
        buffer+=decoder.decode(value,{stream:true});
        const parts=buffer.split("\n\n");buffer=parts.pop()||"";
        for(const part of parts){
          if(!part.startsWith("data: "))continue;
          const event=JSON.parse(part.slice(6));
          if(event.type==="tool_calls")setMessages(m=>m.map((x,i)=>i===m.length-1?{...x,toolCalls:event.data}:x));
          if(event.type==="delta")setMessages(m=>m.map((x,i)=>i===m.length-1?{...x,content:x.content+event.data}:x));
          if(event.type==="error")setMessages(m=>m.map((x,i)=>i===m.length-1?{...x,content:event.data || "The assistant could not complete this request. Please try again."}:x));
          if(event.type==="done")setLoading(false);
        }
      }
    }catch(e){setError(e.message)}finally{setLoading(false)}
  }

  async function track(id){try{const r=await api(`/api/orders/${id}`);setOrders(os=>os.map(o=>o.order_id===id?{...o,status:r.status}:o))}catch(e){setError(e.message)}}
  function logout(){localStorage.removeItem("twiggy_token");setToken("");setMessages([])}

  const filteredRestaurants=restaurants.filter(r=>`${r.name||""} ${r.cuisine||""}`.toLowerCase().includes(restaurantQuery.toLowerCase()));

  if(!token)return (
    <main className="auth-page">
      <section className="brand-panel">
        <div className="brand-mark">TG</div>
        <p className="eyebrow">AI FOOD COMPANION</p>
        <h1>Good food,<br/>made simpler.</h1>
        <p>Discover restaurants, plan with Genie and track every order in one place.</p>
      </section>
      <section className="auth-card">
        <div className="auth-logo">🧞 <span>Twiggy Genie</span></div>
        <h2>{mode==="signup"?"Create your profile":"Welcome back"}</h2>
        <p className="muted">{mode==="signup"?"Tell us what you enjoy and how you eat.":"Paste your existing Twiggy bearer token to continue."}</p>
        <div className="auth-tabs">
          <button className={mode==="signup"?"active":""} onClick={()=>setMode("signup")}>Sign up</button>
          <button className={mode==="login"?"active":""} onClick={()=>setMode("login")}>Login</button>
        </div>
        {mode==="signup"?<>
          <label>Food preference<select value={profile.diet} onChange={e=>setProfile({...profile,diet:e.target.value})}><option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option></select></label>
          <div className="form-grid">
            <label>City<input placeholder="City" value={profile.city} onChange={e=>setProfile({...profile,city:e.target.value})}/></label>
            <label>Budget (₹)<input type="number" value={profile.budget} onChange={e=>setProfile({...profile,budget:e.target.value})}/></label>
          </div>
          <label>Allergens <span className="optional">optional</span><input placeholder="e.g. peanut, dairy" value={profile.allergens} onChange={e=>setProfile({...profile,allergens:e.target.value})}/></label>
          <label>Delivery address <span className="optional">optional</span><input placeholder="Address" value={profile.delivery_address} onChange={e=>setProfile({...profile,delivery_address:e.target.value})}/></label>
          <div className="form-grid">
            <label>Latitude<input type="number" step="any" value={profile.delivery_lat} onChange={e=>setProfile({...profile,delivery_lat:e.target.value})}/></label>
            <label>Longitude<input type="number" step="any" value={profile.delivery_lng} onChange={e=>setProfile({...profile,delivery_lng:e.target.value})}/></label>
          </div>
          <button className="primary wide" onClick={signup} disabled={loading}>{loading?"Creating profile…":"Create my profile"}</button>
        </>:<>
          <label>Bearer token<input type="password" placeholder="Paste existing token" value={loginToken} onChange={e=>setLoginToken(e.target.value)}/></label>
          <button className="primary wide" onClick={login} disabled={loading}>{loading?"Signing in…":"Login"}</button>
        </>}
        {error&&<div className="error-banner">{error}</div>}
      </section>
    </main>
  );

  return (
    <main className="app-shell">
      <nav className="topbar">
        <div className="topbar-brand"><span className="brand-mark small">TG</span><span>Twiggy <b>Genie</b></span></div>
        <div className="profile-summary"><span>{profile.city}</span><span className="dot">•</span><span>{profile.diet}</span><span className="budget-chip">₹{profile.budget} budget</span></div>
        <button className="text-button" onClick={logout}>Logout</button>
      </nav>
      {error&&<div className="error-banner app-error">{error}</div>}

      <div className="workspace">
        <aside className="genie-panel">
          <div className="panel-heading"><div><p className="eyebrow orange">AI ASSISTANT</p><h2>Genie</h2></div><span className="online">Online</span></div>
          <div className="messages">
            {messages.length===0&&<div className="empty-chat"><div>🧞</div><h3>What are you craving?</h3><p>Ask for restaurants, dishes or help with your cart.</p></div>}
            {messages.map((m,i)=><div key={i} className={`message ${m.role}`}>
              <div className="message-meta">{m.role==="user"?"You":"Twiggy Genie"}</div>
              {m.content&&<p>{m.content}</p>}
              {m.toolCalls?.length>0&&<details className="tool-details"><summary>View tool activity</summary>{m.toolCalls.map((t,j)=><pre key={j}>{JSON.stringify(t,null,2)}</pre>)}</details>}
            </div>)}
            {loading&&<div className="message assistant typing"><span></span><span></span><span></span></div>}
            <div ref={chatBottom}/>
          </div>
          <form className="chat-form" onSubmit={sendChat}>
            <input value={chat} onChange={e=>setChat(e.target.value)} placeholder="Ask Genie anything…"/>
            <button disabled={loading} aria-label="Send message">→</button>
          </form>
        </aside>

        <section className="discovery">
          <div className="content-heading">
            <div><p className="eyebrow">DISCOVER</p><h1>Restaurants near you</h1></div>
            <div className="search-box">⌕ <input value={restaurantQuery} onChange={e=>setRestaurantQuery(e.target.value)} placeholder="Search restaurants or cuisine"/></div>
          </div>
          <div className="restaurant-strip">
            {filteredRestaurants.slice(0,12).map(r=><button key={r.id} className={`restaurant-card ${selectedRestaurant?.id===r.id?"selected":""}`} onClick={()=>openMenu(r)}>
              <div className="restaurant-image-wrap">
                <img src={restaurantImage(r)} alt="" loading="lazy" onError={imageFallback}/>
                <span className="rating">★ {r.rating || "—"}</span>
              </div>
              <div className="restaurant-card-copy"><b>{r.name}</b><span>{r.cuisine || "Restaurant"}</span></div>
            </button>)}
          </div>

          <section className="menu-section">
            <div className="menu-heading">
              <div><p className="eyebrow">MENU</p><h2>{selectedRestaurant?selectedRestaurant.name:"Choose a restaurant"}</h2></div>
              {selectedRestaurant&&<span>{menu.length} dishes</span>}
            </div>
            {!selectedRestaurant?<div className="select-placeholder">Select a restaurant above to explore its menu.</div>:<div className="dish-grid">
              {menu.map(d=><article className="dish-card" key={d.id}>
                <div className="dish-image-wrap">
                  <img src={dishImage(d.name)} alt={d.name} loading="lazy" onError={imageFallback}/>
                </div>
                <div className={`veg-mark ${d.veg_type==="veg"?"veg":d.veg_type==="egg"?"egg":"nonveg"}`}><span></span></div>
                <div className="dish-info"><h3>{d.name}</h3><p>{d.prep_minutes ? `${d.prep_minutes} min prep` : "Freshly prepared"}</p></div>
                <div className="dish-actions"><strong>₹{d.price}</strong><button onClick={()=>addDish(d)}>Add <span>+</span></button></div>
              </article>)}
            </div>}
          </section>

          <section className="orders-section">
            <div className="menu-heading"><div><p className="eyebrow">ORDERS</p><h2>Recent orders</h2></div></div>
            {orders.length===0?<p className="muted">Your order history will appear here.</p>:<div className="order-list">{orders.map(o=><article className="order-card" key={o.order_id}><div><b>{o.order_id}</b><span>{o.status}</span></div><strong>₹{o.total_price}</strong><button onClick={()=>track(o.order_id)}>Refresh</button></article>)}</div>}
          </section>
        </section>

        <aside className="cart-panel">
          <div className="panel-heading"><div><p className="eyebrow orange">YOUR ORDER</p><h2>Cart</h2></div><span className="cart-count">{cart.total_items||cart.items?.length||0}</span></div>
          <div className="cart-items">
            {!cart.items?.length?<div className="empty-cart"><div>🛒</div><h3>Your cart is empty</h3><p>Add a dish to get started.</p></div>:cart.items.map(i=><div className="cart-item" key={i.dish_id}>
              <div className="cart-item-main"><b>{i.dish_name}</b><span>₹{i.price}</span></div>
              <div className="quantity-row">
                <div className="quantity-control"><button onClick={()=>setQty(i.dish_id,Math.max(1,i.quantity-1))}>−</button><span>{i.quantity}</span><button onClick={()=>setQty(i.dish_id,i.quantity+1)}>+</button></div>
                <button className="remove-button" onClick={()=>remove(i.dish_id)}>Remove</button>
              </div>
            </div>)}
          </div>
          <div className="cart-summary">
            <div><span>Subtotal</span><strong>₹{cart.total_price||0}</strong></div>
            <div className="budget-line"><span>Profile budget</span><span>₹{profile.budget}</span></div>
            <button className="primary wide" onClick={createPreview} disabled={!cart.items?.length}>Preview order</button>
          </div>
        </aside>
      </div>

      {preview&&<div className="modal-backdrop" onClick={()=>setPreview(null)}><section className="preview-modal" onClick={e=>e.stopPropagation()}>
        <p className="eyebrow orange">FINAL CHECK</p><h2>Order preview</h2>
        {preview.items?.map(i=><div className="preview-row" key={i.dish_id}><span>{i.quantity} × {i.dish_name}</span><strong>₹{i.price*i.quantity}</strong></div>)}
        <div className="preview-total"><span>Total</span><strong>₹{preview.total_price}</strong></div>
        <p className="eta">{preview.eta_note}</p>
        <div className="modal-actions"><button className="secondary" onClick={()=>setPreview(null)}>Cancel</button><button className="primary" onClick={place}>Confirm & place order</button></div>
      </section></div>}
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
